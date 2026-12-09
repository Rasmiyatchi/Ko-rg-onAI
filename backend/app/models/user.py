from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, utcnow

ROLE_FARMER = "farmer"
ROLE_AGRONOMIST = "agronomist"
ROLE_PHARMACY_OWNER = "pharmacy_owner"
ROLE_ADMIN = "admin"
ROLE_SUPERADMIN = "superadmin"  # owner: everything an admin can do + admins, system settings, audit, exports
ROLES = (ROLE_FARMER, ROLE_AGRONOMIST, ROLE_PHARMACY_OWNER, ROLE_ADMIN, ROLE_SUPERADMIN)
ADMIN_ROLES = (ROLE_ADMIN, ROLE_SUPERADMIN)
STAFF_ROLES = (ROLE_AGRONOMIST, ROLE_ADMIN, ROLE_SUPERADMIN)


def is_admin(user) -> bool:
    return user is not None and user.role in ADMIN_ROLES


def is_staff(user) -> bool:
    return user is not None and user.role in STAFF_ROLES


FARM_TYPES = ("household", "farm")

CONSENT_EXTERNAL_AI = "external_ai"  # image is sent to an external AI service (Gemini) — TZ 4.4
CONSENT_TERMS = "terms"
CONSENT_TRAINING = "training_use"  # optional: confirmed photos may be used to retrain our model — TZ 5.4
REQUIRED_CONSENTS = (CONSENT_EXTERNAL_AI, CONSENT_TERMS)
ALL_CONSENTS = (CONSENT_EXTERNAL_AI, CONSENT_TERMS, CONSENT_TRAINING)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Login identifier (owner decision 2026-12-01: e-mail + code). Nullable only for legacy rows.
    email: Mapped[str | None] = mapped_column(String(254), unique=True, index=True)
    # Contact number for deliveries — NOT a login identifier, not unique, not verified.
    phone: Mapped[str | None] = mapped_column(String(16), index=True)
    name: Mapped[str | None] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20), default=ROLE_FARMER, index=True)
    region: Mapped[str | None] = mapped_column(String(40))
    district: Mapped[str | None] = mapped_column(String(40))
    crops: Mapped[list] = mapped_column(JSON, default=list)
    farm_type: Mapped[str] = mapped_column(String(12), default="household")
    language: Mapped[str] = mapped_column(String(8), default="uz-Latn")
    telegram_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    consents: Mapped[list[Consent]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Consent(Base):
    __tablename__ = "consents"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    version: Mapped[str] = mapped_column(String(32))
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped[User] = relationship(back_populates="consents")


class OtpCode(Base):
    __tablename__ = "otp_codes"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), index=True)
    code_hash: Mapped[str] = mapped_column(String(128))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
