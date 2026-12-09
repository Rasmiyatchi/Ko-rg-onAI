"""Encyclopedia (M3) and treatments (M4)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, utcnow

STATUS_DRAFT = "draft"
STATUS_PUBLISHED = "published"

TREATMENT_DRAFT = "draft"
TREATMENT_APPROVED = "approved"
TREATMENT_REJECTED = "rejected"

METHOD_AGROTECHNICAL = "agrotechnical"
METHOD_BIOLOGICAL = "biological"
METHOD_CHEMICAL = "chemical"
TREATMENT_METHODS = (METHOD_AGROTECHNICAL, METHOD_BIOLOGICAL, METHOD_CHEMICAL)
APPLICABLE_TO = ("household", "farm", "both")


class Crop(Base):
    __tablename__ = "crops"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name_uz: Mapped[str] = mapped_column(String(120))
    name_ru: Mapped[str | None] = mapped_column(String(120))
    name_en: Mapped[str | None] = mapped_column(String(120))
    category: Mapped[str | None] = mapped_column(String(32))  # vegetable|fruit|grain|technical
    description_uz: Mapped[str | None] = mapped_column(Text)
    description_ru: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(16), default=STATUS_DRAFT, index=True)
    search_text: Mapped[str] = mapped_column(Text, default="")
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    diseases: Mapped[list[Disease]] = relationship(back_populates="crop", order_by="Disease.id")


class Disease(Base):
    __tablename__ = "diseases"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"), index=True)
    is_healthy: Mapped[bool] = mapped_column(Boolean, default=False)
    kind: Mapped[str] = mapped_column(String(16), default="disease")  # disease|pest|virus|healthy
    name_uz: Mapped[str] = mapped_column(String(160))
    name_ru: Mapped[str | None] = mapped_column(String(160))
    name_en: Mapped[str | None] = mapped_column(String(160))
    scientific_name: Mapped[str | None] = mapped_column(String(160))
    symptoms_uz: Mapped[str | None] = mapped_column(Text)
    symptoms_ru: Mapped[str | None] = mapped_column(Text)
    causes_uz: Mapped[str | None] = mapped_column(Text)
    causes_ru: Mapped[str | None] = mapped_column(Text)
    season_uz: Mapped[str | None] = mapped_column(String(255))
    season_ru: Mapped[str | None] = mapped_column(String(255))
    risk_level: Mapped[str] = mapped_column(String(8), default="medium")  # low|medium|high
    similar: Mapped[list] = mapped_column(JSON, default=list)  # list of disease slugs
    images: Mapped[list] = mapped_column(JSON, default=list)  # [{url, source, license}]
    status: Mapped[str] = mapped_column(String(16), default=STATUS_DRAFT, index=True)
    search_text: Mapped[str] = mapped_column(Text, default="")
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    crop: Mapped[Crop] = relationship(back_populates="diseases")
    treatments: Mapped[list[Treatment]] = relationship(back_populates="disease", order_by="Treatment.sort_order")


class Treatment(Base):
    """A treatment recommendation. Shown to farmers ONLY when status == approved (TZ M4, rule 10.3).

    Chemical treatments additionally require `registry_no` (state register number) to be shown (rule 10.5).
    Dose text is copied from the product label by the agronomist — AI never writes it (rule 10.2).
    """

    __tablename__ = "treatments"

    id: Mapped[int] = mapped_column(primary_key=True)
    disease_id: Mapped[int] = mapped_column(ForeignKey("diseases.id"), index=True)
    method: Mapped[str] = mapped_column(String(16))
    title_uz: Mapped[str] = mapped_column(String(200))
    title_ru: Mapped[str | None] = mapped_column(String(200))
    description_uz: Mapped[str | None] = mapped_column(Text)
    description_ru: Mapped[str | None] = mapped_column(Text)
    product_name: Mapped[str | None] = mapped_column(String(160))
    active_substance: Mapped[str | None] = mapped_column(String(160))
    registry_no: Mapped[str | None] = mapped_column(String(64))
    dosage: Mapped[str | None] = mapped_column(Text)  # label dose, as printed
    application: Mapped[str | None] = mapped_column(Text)  # label application order / timing
    precautions: Mapped[str | None] = mapped_column(Text)
    applicable_to: Mapped[str] = mapped_column(String(12), default="both")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(12), default=TREATMENT_DRAFT, index=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    approved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    disease: Mapped[Disease] = relationship(back_populates="treatments")
