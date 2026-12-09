"""Super admin only: system status, runtime settings, audit log, data export, test e-mail."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterator
from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app import __version__
from app.config import get_settings
from app.core.mailer import MailError, send_email
from app.core.redis_client import get_redis
from app.core.text import EmailError, mask_email, normalize_email
from app.db import get_db, utcnow
from app.deps import api_error, require_roles
from app.engines.keypool import KeyPool
from app.engines.local import LocalEngine
from app.models import (
    AuditLog,
    Crop,
    Diagnosis,
    DiagnosisImage,
    Disease,
    Order,
    Pharmacy,
    PharmacyDocument,
    Treatment,
    User,
)
from app.models.user import ROLE_SUPERADMIN
from app.serializers import iso
from app.services import runtime_settings as rs
from app.services.audit import audit

router = APIRouter(prefix="/api/superadmin", tags=["superadmin"])
superadmin_only = require_roles(ROLE_SUPERADMIN)


# ---------------------------------------------------------------- system status
@router.get("/system")
def system(_: User = Depends(superadmin_only), db: Session = Depends(get_db)):
    s = get_settings()
    out: dict = {"app": {"version": __version__, "env": s.env, "pharmacy_enabled": s.pharmacy_enabled,
                         "seed_demo": s.seed_demo}}

    db_info: dict = {"ok": True, "dialect": db.bind.dialect.name if db.bind else "?"}
    try:
        db.execute(text("SELECT 1"))
        if db_info["dialect"] == "postgresql":
            db_info["size_mb"] = round(db.execute(text("SELECT pg_database_size(current_database())")).scalar() / 2**20, 1)
    except Exception as exc:  # noqa: BLE001
        db_info.update(ok=False, error=type(exc).__name__)
    out["database"] = db_info

    redis_info: dict = {"configured": bool(s.redis_url)}
    r = get_redis()
    if r is not None:
        try:
            redis_info["ok"] = bool(r.ping())
            from rq import Queue, Worker
            from rq.registry import FailedJobRegistry

            q = Queue("diagnoses", connection=r)
            redis_info.update(queue_length=q.count, failed_jobs=FailedJobRegistry(queue=q).count,
                              workers=Worker.count(connection=r))
        except Exception as exc:  # noqa: BLE001
            redis_info.update(ok=False, error=type(exc).__name__)
    out["redis"] = redis_info

    local = LocalEngine()
    out["ai"] = {
        "engine": s.diagnosis_engine,
        "gemini_model": s.gemini_model or None,
        "prompt_version": s.prompt_version,
        "gemini_keys": KeyPool().status(),
        "local_model": local.version if local.available else None,
        "thresholds": {"low": s.conf_low, "high": s.conf_high},
    }
    out["email"] = {
        "provider": s.email_provider,
        "host": s.smtp_host if s.email_provider == "smtp" else None,
        "port": s.smtp_port if s.email_provider == "smtp" else None,
        "security": s.smtp_security if s.email_provider == "smtp" else None,
        "user": mask_email(s.smtp_user) if s.smtp_user else None,
        "from": s.effective_smtp_from,
        "configured": s.email_provider == "console" or bool(s.smtp_host and (s.smtp_user and s.smtp_password
                                                                             or s.smtp_host == "mailpit")),
        "dev_echo": s.otp_dev_echo,
    }
    since = utcnow() - timedelta(days=1)
    out["counts"] = {
        "users": db.scalar(select(func.count(User.id))),
        "diagnoses": db.scalar(select(func.count(Diagnosis.id))),
        "diagnoses_24h": db.scalar(select(func.count(Diagnosis.id)).where(Diagnosis.created_at >= since)),
        "failed_24h": db.scalar(select(func.count(Diagnosis.id)).where(Diagnosis.created_at >= since,
                                                                        Diagnosis.status == "failed")),
        "images": db.scalar(select(func.count(DiagnosisImage.id))),
        "crops_published": db.scalar(select(func.count(Crop.id)).where(Crop.status == "published")),
        "crops_total": db.scalar(select(func.count(Crop.id))),
        "diseases_published": db.scalar(select(func.count(Disease.id)).where(Disease.status == "published")),
        "diseases_total": db.scalar(select(func.count(Disease.id))),
        "treatments_approved": db.scalar(select(func.count(Treatment.id)).where(Treatment.status == "approved")),
        "treatments_total": db.scalar(select(func.count(Treatment.id))),
        "pharmacies": db.scalar(select(func.count(Pharmacy.id))),
        "pharmacy_documents": db.scalar(select(func.count(PharmacyDocument.id))),
    }
    return out


class TestEmailIn(BaseModel):
    to: str = Field(max_length=320)


@router.post("/system/test-email")
def test_email(body: TestEmailIn, me: User = Depends(superadmin_only), db: Session = Depends(get_db)):
    try:
        to = normalize_email(body.to)
    except EmailError:
        raise api_error(400, "invalid_email") from None
    try:
        send_email(to, "Ko'rg'on AI: test xat", "Bu Ko'rg'on AI admin panelidan yuborilgan test xat. Pochta ishlayapti.")
        ok, reason = True, None
    except MailError as exc:
        ok, reason = False, exc.reason
    audit(db, me, "system.test_email", ok=ok, to=mask_email(to), reason=reason)
    db.commit()
    return {"ok": ok, "reason": reason}


# ---------------------------------------------------------------- runtime settings
@router.get("/settings")
def get_settings_list(_: User = Depends(superadmin_only)):
    return rs.all_values()


class SettingsIn(BaseModel):
    values: dict  # {key: value | null (reset to .env default)}


@router.put("/settings")
def put_settings(body: SettingsIn, me: User = Depends(superadmin_only), db: Session = Depends(get_db)):
    saved = {}
    for key, value in body.values.items():
        try:
            saved[key] = rs.set_value(db, key, value, me)
        except rs.SettingError as exc:
            db.rollback()
            raise api_error(400, str(exc), key=key) from None
    audit(db, me, "settings.update", keys=sorted(saved))
    db.commit()
    rs.invalidate()
    return rs.all_values()


# ---------------------------------------------------------------- audit log
@router.get("/audit")
def audit_log(action: str | None = None, actor_id: int | None = None, page: int = Query(1, ge=1),
              _: User = Depends(superadmin_only), db: Session = Depends(get_db)):
    q = select(AuditLog)
    if action:
        q = q.where(AuditLog.action.like(f"{action}%"))
    if actor_id:
        q = q.where(AuditLog.actor_id == actor_id)
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    rows = db.scalars(q.order_by(AuditLog.id.desc()).offset((page - 1) * 50).limit(50)).all()
    actors = {u.id: u for u in db.scalars(select(User).where(User.id.in_({r.actor_id for r in rows if r.actor_id})))}
    return {
        "total": total,
        "items": [
            {"id": r.id, "action": r.action, "target_type": r.target_type, "target_id": r.target_id,
             "details": r.details, "created_at": iso(r.created_at),
             "actor": ({"id": r.actor_id, "name": actors[r.actor_id].name, "email": actors[r.actor_id].email,
                        "role": actors[r.actor_id].role} if r.actor_id in actors else None)}
            for r in rows
        ],
    }


# ---------------------------------------------------------------- CSV export (personal data -> audited)
def _csv(header: list[str], rows: Iterator[list]) -> Iterator[str]:
    buf = io.StringIO()
    w = csv.writer(buf)
    yield "﻿"  # BOM so Excel opens UTF-8 (Uzbek / Russian text) correctly
    w.writerow(header)
    yield buf.getvalue()
    for row in rows:
        buf.seek(0)
        buf.truncate()
        w.writerow(row)
        yield buf.getvalue()


@router.get("/export/{kind}.csv")
def export(kind: str, me: User = Depends(superadmin_only), db: Session = Depends(get_db)):
    if kind == "users":
        header = ["id", "email", "phone", "name", "role", "region", "district", "farm_type", "is_active", "created_at"]
        data = [[u.id, u.email, u.phone, u.name, u.role, u.region, u.district, u.farm_type, u.is_active,
                 iso(u.created_at)] for u in db.scalars(select(User).order_by(User.id))]
    elif kind == "diagnoses":
        crops = {c.id: c.slug for c in db.scalars(select(Crop))}
        diseases = {d.id: d.slug for d in db.scalars(select(Disease))}
        header = ["id", "created_at", "user_id", "source", "district", "status", "outcome", "crop", "disease",
                  "confidence", "needs_review", "engine", "engine_version", "latency_ms", "cache_hit"]
        data = [[d.id, iso(d.created_at), d.user_id, d.source, d.district, d.status, d.outcome, crops.get(d.crop_id),
                 diseases.get(d.disease_id), d.confidence, d.needs_review, d.engine, d.engine_version, d.latency_ms,
                 d.cache_hit] for d in db.scalars(select(Diagnosis).order_by(Diagnosis.id))]
    elif kind == "orders":
        header = ["id", "created_at", "status", "pharmacy_id", "district", "fulfillment", "payment_method",
                  "subtotal_uzs", "delivery_fee_uzs", "platform_fee_uzs", "pharmacy_payout_uzs"]
        data = [[o.id, iso(o.created_at), o.status, o.pharmacy_id, o.district, o.fulfillment, o.payment_method,
                 o.subtotal_uzs, o.delivery_fee_uzs, o.platform_fee_uzs, o.pharmacy_payout_uzs]
                for o in db.scalars(select(Order).order_by(Order.id))]
    else:
        raise api_error(404, "not_found")
    audit(db, me, "export", kind, None, rows=len(data))
    db.commit()
    filename = f"korgon-{kind}-{utcnow().date().isoformat()}.csv"
    return StreamingResponse(_csv(header, iter(data)), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="{filename}"'})
