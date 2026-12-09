"""Settings the super admin can change in the panel without editing .env or restarting.

The value in .env is the default; a value saved in the panel (table app_settings) overrides it.
Secrets (API keys, SMTP password, JWT) are deliberately NOT editable here — they stay in .env.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import session_factory
from app.models import AppSetting, User


@dataclass(frozen=True)
class Spec:
    type: type
    env_attr: str | None
    default: Any = None
    min: float | None = None
    max: float | None = None
    max_len: int = 500


SPECS: dict[str, Spec] = {
    "contact_telegram": Spec(str, "contact_telegram", max_len=64),
    "contact_phone": Spec(str, "contact_phone", max_len=32),
    "contact_email": Spec(str, "contact_email", max_len=254),
    "payment_url": Spec(str, "payment_url", max_len=500),
    "announcement_uz": Spec(str, None, "", max_len=300),
    "announcement_ru": Spec(str, None, "", max_len=300),
    "registration_open": Spec(bool, None, True),
    "chat_enabled": Spec(bool, "chat_enabled"),
    "commission_rate": Spec(float, "commission_rate", min=0.0, max=0.5),
    "order_accept_timeout_min": Spec(int, "order_accept_timeout_min", min=5, max=1440),
    "rate_diagnosis_per_min": Spec(int, "rate_diagnosis_per_min", min=1, max=120),
    "rate_chat_per_min": Spec(int, "rate_chat_per_min", min=1, max=300),
}

_TTL = 5.0
_lock = threading.Lock()
_cache: dict[str, Any] = {}
_loaded_at = 0.0


class SettingError(ValueError):
    pass


def _default(spec: Spec):
    return getattr(get_settings(), spec.env_attr) if spec.env_attr else spec.default


def _load() -> dict[str, Any]:
    global _cache, _loaded_at
    with _lock:
        if time.time() - _loaded_at < _TTL:
            return _cache
    db = session_factory()()
    try:
        rows = {r.key: r.value.get("v") for r in db.scalars(select(AppSetting)).all() if r.key in SPECS}
    finally:
        db.close()
    with _lock:
        _cache, _loaded_at = rows, time.time()
    return rows


def invalidate() -> None:
    global _loaded_at
    with _lock:
        _loaded_at = 0.0


def get(key: str):
    spec = SPECS[key]
    stored = _load()
    return stored[key] if key in stored else _default(spec)


def all_values() -> list[dict]:
    stored = _load()
    return [{"key": k, "value": stored.get(k, _default(s)), "overridden": k in stored,
             "default": _default(s), "type": s.type.__name__, "min": s.min, "max": s.max} for k, s in SPECS.items()]


def coerce(key: str, value: Any):
    if key not in SPECS:
        raise SettingError("unknown_setting")
    spec = SPECS[key]
    try:
        if spec.type is bool:
            if not isinstance(value, bool):
                raise TypeError
            v = value
        elif spec.type is str:
            v = str(value or "").strip()
            if len(v) > spec.max_len:
                raise SettingError("too_long")
        else:  # int / float: reject booleans, strings that are not numbers and fractional ints
            if isinstance(value, bool) or (spec.type is int and isinstance(value, float) and not value.is_integer()):
                raise TypeError
            v = spec.type(value)
    except (TypeError, ValueError) as exc:
        if isinstance(exc, SettingError):
            raise
        raise SettingError("invalid_value") from None
    if spec.min is not None and v < spec.min or spec.max is not None and v > spec.max:
        raise SettingError("out_of_range")
    if key == "contact_telegram":
        v = v.lstrip("@")
    return v


def set_value(db: Session, key: str, value: Any, actor: User | None) -> Any:
    """Validate and store; value None resets to the .env default. Caller commits."""
    if key not in SPECS:
        raise SettingError("unknown_setting")
    row = db.get(AppSetting, key)
    if value is None:
        if row is not None:
            db.delete(row)
        invalidate()
        return _default(SPECS[key])
    v = coerce(key, value)
    if row is None:
        row = AppSetting(key=key, value={"v": v}, updated_by=actor.id if actor else None)
        db.add(row)
    else:
        row.value, row.updated_by = {"v": v}, actor.id if actor else None
    invalidate()
    return v
