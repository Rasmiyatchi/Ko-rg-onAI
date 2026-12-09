from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.geo import DISTRICTS, PILOT_REGION, REGIONS
from app.db import get_db
from app.engines import get_engine
from app.services import runtime_settings as rs

router = APIRouter(prefix="/api", tags=["meta"])

_coverage_cache: dict = {"key": None, "value": None}


def local_model_coverage() -> dict | None:
    """Which crops / diseases our own model knows (from its card), so the scanner can say so before the upload.
    Cached until the card file changes."""
    path = get_settings().local_model_path
    card = Path(path).with_suffix(".json") if path else None
    if not card or not card.exists():
        return None
    key = (str(card), card.stat().st_mtime)
    if _coverage_cache["key"] != key:
        data = json.loads(card.read_text(encoding="utf-8"))
        crops: dict[str, list[str]] = {}
        for lab in data.get("labels", []):
            crops.setdefault(lab["crop_id"], []).append(lab["disease_id"])
        _coverage_cache.update(key=key, value={"version": data.get("version"), "crops": crops})
    return _coverage_cache["value"]


@router.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ok": True}


@router.get("/config")
def config():
    s = get_settings()
    engine = get_engine()
    return {
        "env": s.env,
        "pharmacy_enabled": s.pharmacy_enabled,
        "chat_enabled": rs.get("chat_enabled"),
        "registration_open": rs.get("registration_open"),
        "announcement": {"uz": rs.get("announcement_uz"), "ru": rs.get("announcement_ru")},
        "engine": s.diagnosis_engine,
        "engine_available": engine.available,
        "gemini_available": bool(s.gemini_keys) and s.diagnosis_engine in ("gemini", "hybrid"),
        "model": local_model_coverage() if s.diagnosis_engine in ("local", "hybrid") else None,
        "engine_is_mock": s.diagnosis_engine == "mock",
        "contacts": {"telegram": rs.get("contact_telegram"), "phone": rs.get("contact_phone"),
                     "email": rs.get("contact_email")},
        "payment_url": rs.get("payment_url"),
        "regions": REGIONS,
        "districts": DISTRICTS,
        "pilot_region": PILOT_REGION,
        "consent_version": s.consent_version,
        "dev_mailbox_url": s.dev_mailbox_url if s.env == "dev" else "",
        "limits": {"max_images": s.max_images, "max_image_mb": s.max_image_mb, "min_image_side": s.min_image_side},
        "thresholds": {"low": s.conf_low, "high": s.conf_high},
    }
