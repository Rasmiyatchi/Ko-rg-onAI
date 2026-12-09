"""E-mail login codes (TZ M1, adapted: owner chose e-mail instead of SMS on 2026-12-01).

Shared by the web API (routers/auth.py) and the Telegram bot, so both follow the same rules:
codes are 6 digits, stored HMAC-hashed, expire (OTP_TTL_SEC), have an attempt limit, are rate-limited
per address and per client IP, and the API never reveals whether an address is registered.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core import ratelimit
from app.core.mailer import MailError, login_code_message, send_email
from app.core.security import generate_otp, hash_otp, verify_otp_hash
from app.core.text import EmailError, mask_email, normalize_email
from app.db import utcnow
from app.models import Consent, OtpCode, User
from app.models.user import ALL_CONSENTS, REQUIRED_CONSENTS
from app.services import runtime_settings as rs

log = logging.getLogger("korgon.otp")


class OtpError(Exception):
    def __init__(self, status: int, code: str, **extra):
        super().__init__(code)
        self.status, self.code, self.extra = status, code, extra


def _email(raw: str) -> str:
    try:
        return normalize_email(raw)
    except EmailError:
        raise OtpError(400, "invalid_email") from None


def _limit(key: str, limit: int, window: int) -> None:
    h = ratelimit.hit(key, limit, window)
    if not h.allowed:
        raise OtpError(429, "rate_limited", retry_after=h.retry_after)


def _aware(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=utcnow().tzinfo)


def request_code(db: Session, raw_email: str, client_ip: str | None = None) -> tuple[str, str]:
    """Create + e-mail a code. Returns (normalized_email, code); the caller decides whether to echo the code."""
    s = get_settings()
    email = _email(raw_email)
    _limit(f"otp:{email}", s.rate_otp_per_min, 60)  # TZ 9: 1 code per minute per address
    if client_ip:
        _limit(f"otp-ip:{client_ip}", s.rate_otp_per_ip_hour, 3600)
    code = generate_otp()
    row = OtpCode(email=email, code_hash=hash_otp(email, code), expires_at=utcnow() + timedelta(seconds=s.otp_ttl_sec))
    db.add(row)
    db.commit()
    subject, text, html_body = login_code_message(code, max(1, s.otp_ttl_sec // 60))
    try:
        send_email(email, subject, text, html_body)
    except MailError:
        db.delete(row)  # an undelivered code must not stay valid
        db.commit()
        raise OtpError(502, "email_send_failed") from None
    log.info("login code sent to %s", mask_email(email))
    return email, code


def verify_code(db: Session, raw_email: str, code: str, consents: list[str] | set[str]) -> tuple[User, bool]:
    """Check the code; create the account on first login (requires consents). Returns (user, is_new)."""
    s = get_settings()
    email = _email(raw_email)
    _limit(f"otp-verify:{email}", 10, 60)
    otp = db.scalar(
        select(OtpCode).where(OtpCode.email == email, OtpCode.consumed_at.is_(None)).order_by(OtpCode.id.desc()).limit(1)
    )
    if otp is None or _aware(otp.expires_at) < utcnow():
        raise OtpError(400, "otp_expired")
    if otp.attempts >= s.otp_max_attempts:
        raise OtpError(400, "otp_too_many_attempts")
    if not verify_otp_hash(email, (code or "").strip(), otp.code_hash):
        otp.attempts += 1
        db.commit()
        raise OtpError(400, "otp_invalid")

    user = db.scalar(select(User).where(User.email == email))
    accepted = {c for c in consents if c in ALL_CONSENTS}
    is_new = user is None
    if is_new and not rs.get("registration_open"):
        raise OtpError(403, "registration_closed")
    have = {c.kind for c in user.consents} if user else set()
    missing = [c for c in REQUIRED_CONSENTS if c not in have and c not in accepted]
    if missing:  # new users and accounts created by an admin; the code stays valid so the client can resubmit
        raise OtpError(400, "consent_required", missing=missing)
    if is_new:
        user = User(email=email)
        db.add(user)
        db.flush()
    if not user.is_active:
        raise OtpError(403, "user_blocked")
    existing = {c.kind for c in user.consents}
    for kind in accepted - existing:
        user.consents.append(Consent(kind=kind, version=s.consent_version))
    otp.consumed_at = utcnow()
    db.commit()
    log.info("login %s (new=%s)", mask_email(email), is_new)
    return user, is_new
