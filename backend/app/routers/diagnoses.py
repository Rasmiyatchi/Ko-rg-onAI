"""M2 diagnosis + M5 history. A user only ever sees their own diagnoses (agronomist/admin use M6 routes)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.geo import DISTRICT_IDS
from app.core.images import ImageRejected, process_image
from app.core.storage import get_storage
from app.db import get_db
from app.deps import api_error, enforce_rate, get_current_user
from app.models import Crop, Diagnosis, DiagnosisImage, Disease, User
from app.models.user import CONSENT_EXTERNAL_AI, is_staff
from app.serializers import crop_out, diagnosis_brief, disease_out, iso, treatment_out
from app.services import runtime_settings as rs
from app.services.catalog import WARNING_KEY, WARNING_TEXT_UZ, visible_treatments
from app.services.diagnosis import create_diagnosis, enqueue

router = APIRouter(prefix="/api/diagnoses", tags=["diagnoses"])


def _load_for(db: Session, diagnosis_id: int, user: User) -> Diagnosis:
    dx = db.get(Diagnosis, diagnosis_id)
    if dx is None:
        raise api_error(404, "not_found")
    if dx.user_id != user.id and not is_staff(user):
        raise api_error(404, "not_found")  # do not reveal that it exists
    return dx


def diagnosis_full(db: Session, dx: Diagnosis, viewer: User, staff_view: bool = False) -> dict:
    s = get_settings()
    disease = db.get(Disease, dx.disease_id) if dx.disease_id else None
    crop = db.get(Crop, dx.crop_id) if dx.crop_id else None
    out = diagnosis_brief(dx, disease, crop)

    ids = [p.get("disease_db_id") for p in dx.top_predictions or [] if p.get("disease_db_id")]
    names = {d.id: d for d in db.scalars(select(Disease).where(Disease.id.in_(ids))).all()} if ids else {}
    crops = {c.id: c for c in db.scalars(select(Crop)).all()}
    out["predictions"] = [
        {
            "confidence": p["confidence"],
            "disease": disease_out(names[p["disease_db_id"]]) if p.get("disease_db_id") in names else None,
            "crop": crop_out(crops[p["crop_db_id"]]) if p.get("crop_db_id") in crops else None,
        }
        for p in dx.top_predictions or []
    ]
    out["quality_issues"] = dx.quality_issues or []
    out["reasoning_short"] = dx.reasoning_short
    out["engine_version"] = dx.engine_version
    out["latency_ms"] = dx.latency_ms
    out["cache_hit"] = dx.cache_hit
    out["finished_at"] = iso(dx.finished_at)
    out["thresholds"] = {"low": s.conf_low, "high": s.conf_high}

    # Treatments only for a confident, non-healthy result; never for "uncertain" (no guessing — M2).
    out["treatments"] = []
    out["treatment_state"] = None
    if dx.outcome == "confident" and disease is not None and not disease.is_healthy:
        owner = db.get(User, dx.user_id)
        ts = visible_treatments(db, disease.id, owner.farm_type if owner else None)
        out["treatments"] = [treatment_out(t) for t in ts]
        out["treatment_state"] = "ready" if ts else "not_prepared"
        out["warning"] = {"key": WARNING_KEY, "text_uz": WARNING_TEXT_UZ}
        out["disease_detail"] = disease_out(disease, full=disease.status == "published")
    if staff_view:
        out["engine_details"] = dx.engine_details
        out["feedback"] = [
            {
                "id": f.id,
                "verdict": f.verdict,
                "correct_disease_id": f.correct_disease_id,
                "comment": f.comment,
                "agronomist_id": f.agronomist_id,
                "created_at": iso(f.created_at),
            }
            for f in dx.feedback
        ]
        owner = db.get(User, dx.user_id)
        out["user"] = {"id": owner.id, "name": owner.name, "district": owner.district} if owner else None
    return out


@router.post("", status_code=202)
def create(
    images: list[UploadFile] = File(...),
    district: str | None = Form(default=None),
    crop: str | None = Form(default=None, max_length=40),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    s = get_settings()
    if not any(c.kind == CONSENT_EXTERNAL_AI for c in user.consents):
        raise api_error(403, "consent_required", missing=[CONSENT_EXTERNAL_AI])
    enforce_rate(f"dx:{user.id}", rs.get("rate_diagnosis_per_min"), 60)  # TZ 9: 10 per minute per user
    if not images:
        raise api_error(400, "no_images")
    if len(images) > s.max_images:
        raise api_error(400, "too_many_images", max=s.max_images)
    if district and district not in DISTRICT_IDS:
        raise api_error(400, "invalid_district")
    crop = (crop or "").strip() or None
    if crop and db.scalar(select(Crop.id).where(Crop.slug == crop)) is None:
        raise api_error(400, "invalid_crop")
    processed = []
    for f in images:
        data = f.file.read(int(s.max_image_mb * 1024 * 1024) + 1)
        try:
            processed.append(process_image(data))
        except ImageRejected as exc:
            raise api_error(413 if exc.code == "too_large" else 400, exc.code, filename=f.filename) from None
    dx = create_diagnosis(db, user, processed, district=district, crop_hint=crop)
    enqueue(dx.id)
    db.refresh(dx)
    return {"id": dx.id, "status": dx.status}


@router.get("")
def history(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = select(Diagnosis).where(Diagnosis.user_id == user.id)
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    rows = db.scalars(q.order_by(Diagnosis.id.desc()).offset((page - 1) * size).limit(size)).all()
    diseases = {d.id: d for d in db.scalars(select(Disease)).all()}
    crops = {c.id: c for c in db.scalars(select(Crop)).all()}
    return {
        "total": total,
        "page": page,
        "items": [diagnosis_brief(d, diseases.get(d.disease_id), crops.get(d.crop_id)) for d in rows],
    }


@router.get("/{diagnosis_id}")
def detail(diagnosis_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    dx = _load_for(db, diagnosis_id, user)
    return diagnosis_full(db, dx, user, staff_view=is_staff(user))


@router.get("/{diagnosis_id}/images/{image_id}")
def image(diagnosis_id: int, image_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    dx = _load_for(db, diagnosis_id, user)  # owner, agronomist, admin only (TZ 9)
    img = db.get(DiagnosisImage, image_id)
    if img is None or img.diagnosis_id != dx.id:
        raise api_error(404, "not_found")
    return Response(
        content=get_storage().get(img.storage_key),
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=3600"},
    )
