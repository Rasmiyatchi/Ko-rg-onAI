"""M1: e-mail + one-time code login (owner decision 2026-12-01, replaces SMS), JWT, profile, consents."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.geo import DISTRICT_IDS, PILOT_REGION, REGION_IDS
from app.core.security import create_token
from app.core.text import PhoneError, normalize_phone
from app.db import get_db
from app.deps import api_error, get_current_user
from app.models import Consent, Crop, User
from app.models.user import ALL_CONSENTS, FARM_TYPES, REQUIRED_CONSENTS
from app.serializers import user_out
from app.services.otp import OtpError, request_code, verify_code

router = APIRouter(prefix="/api", tags=["auth"])


class OtpRequestIn(BaseModel):
    email: str = Field(max_length=320)


class OtpVerifyIn(BaseModel):
    email: str = Field(max_length=320)
    code: str = Field(min_length=4, max_length=8)
    consents: list[str] = []


class ProfileIn(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=32)  # contact for deliveries, optional
    region: str | None = None
    district: str | None = None
    crops: list[str] | None = None
    farm_type: str | None = None
    language: str | None = None


class ConsentIn(BaseModel):
    kind: str
    accepted: bool = True


def _http(exc: OtpError) -> HTTPException:
    headers = {"Retry-After": str(exc.extra["retry_after"])} if "retry_after" in exc.extra else None
    return HTTPException(status_code=exc.status, detail={"error": exc.code, **exc.extra}, headers=headers)


@router.post("/auth/otp/request")
def request_otp(body: OtpRequestIn, request: Request, db: Session = Depends(get_db)):
    s = get_settings()
    client_ip = request.client.host if request.client else None
    try:
        _email, code = request_code(db, body.email, client_ip)
    except OtpError as exc:
        raise _http(exc) from None
    out = {"sent": True, "expires_in": s.otp_ttl_sec}  # same answer for new and existing addresses
    if s.otp_dev_echo and s.env != "prod":
        out["dev_code"] = code
    return out


@router.post("/auth/otp/verify")
def verify_otp(body: OtpVerifyIn, db: Session = Depends(get_db)):
    try:
        user, is_new = verify_code(db, body.email, body.code, body.consents)
    except OtpError as exc:
        raise _http(exc) from None
    return {"token": create_token(user.id, user.role), "user": user_out(user, user.consents), "is_new": is_new}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_out(user, user.consents)


@router.put("/me")
def update_me(body: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.name is not None:
        user.name = body.name.strip() or None
    if body.phone is not None:
        if body.phone.strip():
            try:
                user.phone = normalize_phone(body.phone)
            except PhoneError:
                raise api_error(400, "invalid_phone") from None
        else:
            user.phone = None
    if body.region is not None:
        if body.region not in REGION_IDS:
            raise api_error(400, "invalid_region")
        user.region = body.region
        if body.region != PILOT_REGION:
            user.district = None
    if body.district is not None:
        if body.district and body.district not in DISTRICT_IDS:
            raise api_error(400, "invalid_district")
        user.district = body.district or None
    if body.crops is not None:
        known = set(db.scalars(select(Crop.slug)).all())
        user.crops = [c for c in dict.fromkeys(body.crops) if c in known]
    if body.farm_type is not None:
        if body.farm_type not in FARM_TYPES:
            raise api_error(400, "invalid_farm_type")
        user.farm_type = body.farm_type
    if body.language is not None:
        if body.language not in ("uz-Latn", "uz-Cyrl", "ru"):
            raise api_error(400, "invalid_language")
        user.language = body.language
    db.commit()
    return user_out(user, user.consents)


@router.post("/me/consents")
def set_consent(body: ConsentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.kind not in ALL_CONSENTS:
        raise api_error(400, "invalid_consent")
    if body.kind in REQUIRED_CONSENTS and not body.accepted:
        raise api_error(400, "consent_required_for_service")
    current = [c for c in user.consents if c.kind == body.kind]
    if body.accepted and not current:
        user.consents.append(Consent(kind=body.kind, version=get_settings().consent_version))
    if not body.accepted:
        for c in current:
            user.consents.remove(c)
    db.commit()
    return user_out(user, user.consents)
