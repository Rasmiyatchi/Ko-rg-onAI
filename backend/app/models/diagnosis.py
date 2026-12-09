"""Diagnoses (M2), history (M5), agronomist feedback (M6), engine cache (TZ 4.3)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, utcnow

# processing status
DX_PENDING = "pending"
DX_PROCESSING = "processing"
DX_DONE = "done"
DX_FAILED = "failed"

# outcome of a finished diagnosis
OUT_CONFIDENT = "confident"  # top-1 >= CONF_LOW, engines agree (or single engine)
OUT_UNCERTAIN = "uncertain"  # engines disagree -> top-2 shown, needs_review
OUT_NOT_DETECTED = "not_detected"  # nothing above CONF_LOW / "unknown"
OUT_NOT_PLANT = "not_plant"
OUT_BAD_QUALITY = "bad_quality"

FEEDBACK_VERDICTS = ("correct", "incorrect", "other_disease")


class Diagnosis(Base):
    __tablename__ = "diagnoses"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(12), default=DX_PENDING, index=True)
    outcome: Mapped[str | None] = mapped_column(String(16))
    source: Mapped[str] = mapped_column(String(12), default="web")  # web|telegram
    region: Mapped[str | None] = mapped_column(String(40))
    district: Mapped[str | None] = mapped_column(String(40), index=True)

    # TZ 4.6 — stored for every diagnosis
    engine: Mapped[str | None] = mapped_column(String(32))
    engine_version: Mapped[str | None] = mapped_column(String(120))
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    top_predictions: Mapped[list] = mapped_column(JSON, default=list)
    engine_details: Mapped[dict] = mapped_column(JSON, default=dict)  # per-engine raw top-k (debug)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    cache_hit: Mapped[bool] = mapped_column(Boolean, default=False)

    crop_hint: Mapped[str | None] = mapped_column(String(40))  # crop slug the farmer chose before the photo
    crop_id: Mapped[int | None] = mapped_column(ForeignKey("crops.id"))
    disease_id: Mapped[int | None] = mapped_column(ForeignKey("diseases.id"), index=True)
    confidence: Mapped[float | None] = mapped_column(Float)
    reasoning_short: Mapped[str | None] = mapped_column(Text)
    quality_issues: Mapped[list] = mapped_column(JSON, default=list)
    images_sha256: Mapped[str | None] = mapped_column(String(64), index=True)
    error_code: Mapped[str | None] = mapped_column(String(32))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    images: Mapped[list[DiagnosisImage]] = relationship(
        back_populates="diagnosis", cascade="all, delete-orphan", order_by="DiagnosisImage.id"
    )
    feedback: Mapped[list[DiagnosisFeedback]] = relationship(
        back_populates="diagnosis", cascade="all, delete-orphan", order_by="DiagnosisFeedback.id"
    )


class DiagnosisImage(Base):
    __tablename__ = "diagnosis_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    diagnosis_id: Mapped[int] = mapped_column(ForeignKey("diagnoses.id", ondelete="CASCADE"), index=True)
    storage_key: Mapped[str] = mapped_column(String(255))
    sha256: Mapped[str] = mapped_column(String(64))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    quality_ok: Mapped[bool] = mapped_column(Boolean, default=True)
    quality_issue: Mapped[str | None] = mapped_column(String(32))

    diagnosis: Mapped[Diagnosis] = relationship(back_populates="images")


class DiagnosisFeedback(Base):
    __tablename__ = "diagnosis_feedback"

    id: Mapped[int] = mapped_column(primary_key=True)
    diagnosis_id: Mapped[int] = mapped_column(ForeignKey("diagnoses.id", ondelete="CASCADE"), index=True)
    agronomist_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    verdict: Mapped[str] = mapped_column(String(16))
    correct_disease_id: Mapped[int | None] = mapped_column(ForeignKey("diseases.id"))
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    diagnosis: Mapped[Diagnosis] = relationship(back_populates="feedback")


class EngineCache(Base):
    """Result cache keyed by the SHA-256 of the processed images — the same photo is never re-sent."""

    __tablename__ = "engine_cache"
    __table_args__ = (UniqueConstraint("images_sha256", "engine", "engine_version", name="uq_engine_cache"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    images_sha256: Mapped[str] = mapped_column(String(64), index=True)
    engine: Mapped[str] = mapped_column(String(32))
    engine_version: Mapped[str] = mapped_column(String(120))
    result: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
