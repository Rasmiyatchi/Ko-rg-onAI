"""Diagnosis pipeline (M2): store images -> queue -> engine (with cache) -> outcome -> persist (TZ 4.6)."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.images import ProcessedImage, combined_sha256
from app.core.storage import get_storage
from app.db import session_factory, utcnow
from app.engines import get_engine
from app.engines.base import UNKNOWN, EngineResult, Label
from app.models import Crop, Diagnosis, DiagnosisImage, Disease, EngineCache, User
from app.models.diagnosis import (
    DX_DONE,
    DX_FAILED,
    DX_PENDING,
    DX_PROCESSING,
    OUT_BAD_QUALITY,
    OUT_CONFIDENT,
    OUT_NOT_DETECTED,
    OUT_NOT_PLANT,
    OUT_UNCERTAIN,
)

log = logging.getLogger("korgon.diagnosis")


def load_candidates(db: Session, crop: str | None = None) -> list[Label]:
    """Closed list for the engines: every disease of every crop in our taxonomy (draft or published —
    publication controls what content farmers can read, not what the model may answer).
    crop = slug the farmer picked: only that crop's labels (a smaller list is answered more accurately)."""
    q = select(Disease, Crop).join(Crop, Disease.crop_id == Crop.id)
    if crop:
        q = q.where(Crop.slug == crop)
    rows = db.execute(q.order_by(Disease.id)).all()
    return [
        Label(
            crop_id=c.slug,
            disease_id=d.slug,
            crop_name=c.name_uz,
            disease_name=d.name_uz,
            name_en=d.name_en or "",
            scientific_name=d.scientific_name or "",
        )
        for d, c in rows
    ]


def create_diagnosis(db: Session, user: User, images: list[ProcessedImage], source: str = "web",
                     district: str | None = None, crop_hint: str | None = None) -> Diagnosis:
    storage = get_storage()
    dx = Diagnosis(
        user_id=user.id,
        status=DX_PENDING,
        source=source,
        region=user.region,
        district=district or user.district,
        crop_hint=crop_hint,
        images_sha256=combined_sha256([i.sha256 for i in images if not i.quality_issue] or [i.sha256 for i in images]),
        quality_issues=[i.quality_issue for i in images if i.quality_issue],
    )
    db.add(dx)
    db.flush()
    for img in images:
        key = storage.put(f"diagnoses/{dx.id}", img.jpeg, "jpg", "image/jpeg")
        dx.images.append(
            DiagnosisImage(
                storage_key=key,
                sha256=img.sha256,
                width=img.width,
                height=img.height,
                quality_ok=img.quality_issue is None,
                quality_issue=img.quality_issue,
            )
        )
    db.commit()
    return dx


def enqueue(diagnosis_id: int) -> None:
    s = get_settings()
    if s.diagnosis_queue == "rq" and s.redis_url:
        from rq import Queue

        from app.core.redis_client import get_redis

        Queue("diagnoses", connection=get_redis()).enqueue(
            "app.workers.tasks.run_diagnosis", diagnosis_id, job_timeout=300, result_ttl=0
        )
    else:
        run_diagnosis(diagnosis_id)


def decide_outcome(result: EngineResult) -> tuple[str, bool]:
    """Returns (outcome, needs_review) — TZ 4.5 / M2 / rule 10.1."""
    s = get_settings()
    if not result.is_plant:
        return OUT_NOT_PLANT, False
    if result.uncertain:
        return OUT_UNCERTAIN, True
    top = result.top1
    if top is None or top.disease_id == UNKNOWN or top.confidence < s.conf_low:
        return OUT_NOT_DETECTED, result.needs_review
    return OUT_CONFIDENT, result.needs_review


def run_diagnosis(diagnosis_id: int) -> None:
    db = session_factory()()
    try:
        _run(db, diagnosis_id)
    except Exception:  # noqa: BLE001
        log.exception("diagnosis %s crashed", diagnosis_id)
        db.rollback()
        dx = db.get(Diagnosis, diagnosis_id)
        if dx is not None:
            dx.status, dx.error_code, dx.finished_at = DX_FAILED, "error", utcnow()
            db.commit()
    finally:
        db.close()


def _run(db: Session, diagnosis_id: int) -> None:
    dx = db.get(Diagnosis, diagnosis_id)
    if dx is None or dx.status not in (DX_PENDING, DX_PROCESSING):
        return
    dx.status = DX_PROCESSING
    db.commit()

    good = [img for img in dx.images if img.quality_ok]
    if not good:  # TZ 4.5 step 1: reject dark/blurry/not-a-photo before any engine call
        dx.status, dx.outcome, dx.finished_at = DX_DONE, OUT_BAD_QUALITY, utcnow()
        db.commit()
        return

    engine = get_engine()
    candidates = (load_candidates(db, dx.crop_hint) if dx.crop_hint else None) or load_candidates(db)
    # the same photo answered for "any crop" and for "cucumber" are different results -> separate cache keys
    cache_version = f"{engine.version}|crop={dx.crop_hint}" if dx.crop_hint else engine.version
    cache_row = db.scalar(
        select(EngineCache).where(
            EngineCache.images_sha256 == dx.images_sha256,
            EngineCache.engine == engine.name,
            EngineCache.engine_version == cache_version,
        )
    )
    if cache_row is not None:  # step 2: same photo is never sent to the engine twice
        result = EngineResult.from_cache(cache_row.result)
        dx.cache_hit = True
    else:
        storage = get_storage()
        images = [storage.get(img.storage_key) for img in good]
        result = engine.predict(images, candidates)
        if result.ok:
            db.add(
                EngineCache(
                    images_sha256=dx.images_sha256,
                    engine=engine.name,
                    engine_version=cache_version,
                    result=result.to_cache(),
                )
            )

    dx.engine = result.engine
    dx.engine_version = result.version
    dx.latency_ms = result.latency_ms
    dx.engine_details = result.details or {result.engine: result.summary()}
    dx.reasoning_short = result.reasoning_short
    dx.finished_at = utcnow()

    if not result.ok:
        dx.status, dx.error_code = DX_FAILED, result.error
        db.commit()
        return

    by_slug = {d.slug: d for d in db.scalars(select(Disease)).all()}
    crop_by_id = {c.id: c for c in db.scalars(select(Crop)).all()}
    top = []
    for p in result.top_k:
        d = by_slug.get(p.disease_id)
        top.append(
            {
                "crop_id": p.crop_id,
                "disease_id": p.disease_id,
                "confidence": round(p.confidence, 4),
                "disease_db_id": d.id if d else None,
                "crop_db_id": d.crop_id if d else None,
            }
        )
    dx.top_predictions = top
    dx.outcome, dx.needs_review = decide_outcome(result)
    if dx.outcome in (OUT_CONFIDENT, OUT_UNCERTAIN) and top and top[0]["disease_db_id"]:
        dx.disease_id = top[0]["disease_db_id"]
        dx.crop_id = top[0]["crop_db_id"]
        dx.confidence = top[0]["confidence"]
    elif top:
        dx.confidence = top[0]["confidence"]
        if top[0]["crop_db_id"] in crop_by_id:
            dx.crop_id = top[0]["crop_db_id"]
    dx.status = DX_DONE
    db.commit()
