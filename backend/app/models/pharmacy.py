"""Agro-pharmacy (TZ 7, MVP-2). All routes using these models are mounted only when PHARMACY_ENABLED=true."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, utcnow

PH_PENDING = "pending"
PH_VERIFIED = "verified"
PH_REJECTED = "rejected"
PH_SUSPENDED = "suspended"

DELIVERY_MODES = ("self", "pickup", "partner")
PRODUCT_CATEGORIES = ("fungicide", "insecticide", "herbicide", "fertilizer", "biological", "other")

# order statuses (TZ 7.4)
O_CREATED = "created"
O_AWAITING_PAYMENT = "awaiting_payment"
O_PAID = "paid"
O_ACCEPTED = "accepted"
O_PREPARING = "preparing"
O_SHIPPED = "shipped"
O_DELIVERED = "delivered"
O_PAID_CASH = "paid_cash"
O_REJECTED = "rejected_by_pharmacy"
O_CANCELLED = "cancelled"
O_DISPUTE = "dispute"
O_RESOLVED = "resolved"
O_REFUNDED = "refunded"


class Pharmacy(Base):
    __tablename__ = "pharmacies"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    stir: Mapped[str] = mapped_column(String(16))
    address: Mapped[str] = mapped_column(String(255))
    region: Mapped[str] = mapped_column(String(40), default="toshkent_vil")
    district: Mapped[str] = mapped_column(String(40), index=True)
    phone: Mapped[str] = mapped_column(String(16))
    work_hours: Mapped[str] = mapped_column(String(80))
    license_no: Mapped[str] = mapped_column(String(64))
    license_valid_until: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(12), default=PH_PENDING, index=True)
    delivery_mode: Mapped[str] = mapped_column(String(10), default="self")
    lat: Mapped[float | None] = mapped_column(Float)
    lng: Mapped[float | None] = mapped_column(Float)
    commission_rate: Mapped[float | None] = mapped_column(Float)  # per-pharmacy override
    rating_avg: Mapped[float] = mapped_column(Float, default=0.0)
    rating_count: Mapped[int] = mapped_column(Integer, default=0)
    status_note: Mapped[str | None] = mapped_column(Text)
    verified_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    documents: Mapped[list[PharmacyDocument]] = relationship(back_populates="pharmacy", cascade="all, delete-orphan")
    zones: Mapped[list[DeliveryZone]] = relationship(back_populates="pharmacy", cascade="all, delete-orphan")


class PharmacyRequiredDoc(Base):
    """Configurable list of onboarding documents (the lawyer decides the final list — TZ 7.2)."""

    __tablename__ = "pharmacy_required_docs"

    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    title_uz: Mapped[str] = mapped_column(String(200))
    title_ru: Mapped[str | None] = mapped_column(String(200))
    required: Mapped[bool] = mapped_column(Boolean, default=True)


class PharmacyDocument(Base):
    __tablename__ = "pharmacy_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    pharmacy_id: Mapped[int] = mapped_column(ForeignKey("pharmacies.id", ondelete="CASCADE"), index=True)
    doc_code: Mapped[str] = mapped_column(String(32))
    storage_key: Mapped[str] = mapped_column(String(255))
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(80))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    pharmacy: Mapped[Pharmacy] = relationship(back_populates="documents")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    active_substance: Mapped[str | None] = mapped_column(String(200))
    manufacturer: Mapped[str | None] = mapped_column(String(160))
    pack_size: Mapped[str | None] = mapped_column(String(60))
    registry_no: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # NOT NULL — TZ 7.3
    category: Mapped[str] = mapped_column(String(16), default="other")
    image_url: Mapped[str | None] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TreatmentProduct(Base):
    __tablename__ = "treatment_products"

    treatment_id: Mapped[int] = mapped_column(ForeignKey("treatments.id", ondelete="CASCADE"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)


class ProductAnalog(Base):
    """Same active substance. Offered to farmers only after an agronomist approved it (TZ 7.3)."""

    __tablename__ = "product_analogs"
    __table_args__ = (UniqueConstraint("product_id", "analog_product_id", name="uq_product_analog"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    analog_product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    approved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PharmacyStock(Base):
    __tablename__ = "pharmacy_stock"
    __table_args__ = (UniqueConstraint("pharmacy_id", "product_id", name="uq_pharmacy_product"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    pharmacy_id: Mapped[int] = mapped_column(ForeignKey("pharmacies.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    price_uzs: Mapped[int] = mapped_column(Integer)
    qty: Mapped[int] = mapped_column(Integer, default=0)  # available (already reserved qty is subtracted)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    product: Mapped[Product] = relationship()


class DeliveryZone(Base):
    __tablename__ = "delivery_zones"
    __table_args__ = (UniqueConstraint("pharmacy_id", "district", name="uq_zone"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    pharmacy_id: Mapped[int] = mapped_column(ForeignKey("pharmacies.id", ondelete="CASCADE"), index=True)
    district: Mapped[str] = mapped_column(String(40), index=True)
    fee_uzs: Mapped[int] = mapped_column(Integer, default=0)
    min_order_uzs: Mapped[int] = mapped_column(Integer, default=0)
    eta_hours: Mapped[int] = mapped_column(Integer, default=24)

    pharmacy: Mapped[Pharmacy] = relationship(back_populates="zones")


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    pharmacy_id: Mapped[int] = mapped_column(ForeignKey("pharmacies.id"), index=True)
    status: Mapped[str] = mapped_column(String(24), default=O_CREATED, index=True)
    fulfillment: Mapped[str] = mapped_column(String(10), default="delivery")  # delivery|pickup
    payment_method: Mapped[str] = mapped_column(String(10), default="cash")
    subtotal_uzs: Mapped[int] = mapped_column(Integer, default=0)
    delivery_fee_uzs: Mapped[int] = mapped_column(Integer, default=0)
    commission_rate: Mapped[float] = mapped_column(Float, default=0.0)
    platform_fee_uzs: Mapped[int] = mapped_column(Integer, default=0)
    pharmacy_payout_uzs: Mapped[int] = mapped_column(Integer, default=0)
    address: Mapped[str | None] = mapped_column(String(255))
    district: Mapped[str] = mapped_column(String(40))
    phone: Mapped[str] = mapped_column(String(16))
    comment: Mapped[str | None] = mapped_column(Text)
    eta_hours: Mapped[int | None] = mapped_column(Integer)
    diagnosis_id: Mapped[int | None] = mapped_column(ForeignKey("diagnoses.id"))
    accept_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    items: Mapped[list[OrderItem]] = relationship(back_populates="order", cascade="all, delete-orphan")
    events: Mapped[list[OrderEvent]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderEvent.id"
    )
    pharmacy: Mapped[Pharmacy] = relationship()


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    name: Mapped[str] = mapped_column(String(160))
    registry_no: Mapped[str] = mapped_column(String(64))
    qty: Mapped[int] = mapped_column(Integer)
    price_uzs: Mapped[int] = mapped_column(Integer)

    order: Mapped[Order] = relationship(back_populates="items")


class OrderEvent(Base):
    __tablename__ = "order_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(24))
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))  # None = system
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    order: Mapped[Order] = relationship(back_populates="events")


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(12))  # cash|click|payme
    status: Mapped[str] = mapped_column(String(12))  # pending|paid|refunded
    amount_uzs: Mapped[int] = mapped_column(Integer)
    provider_tx_id: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Payout(Base):
    __tablename__ = "payouts"
    __table_args__ = (UniqueConstraint("pharmacy_id", "period_from", "period_to", name="uq_payout_period"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    pharmacy_id: Mapped[int] = mapped_column(ForeignKey("pharmacies.id"), index=True)
    period_from: Mapped[date] = mapped_column(Date)
    period_to: Mapped[date] = mapped_column(Date)
    orders_count: Mapped[int] = mapped_column(Integer, default=0)
    gross_uzs: Mapped[int] = mapped_column(Integer, default=0)
    platform_fee_uzs: Mapped[int] = mapped_column(Integer, default=0)
    amount_uzs: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(12), default="pending")  # pending|paid
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    pharmacy_id: Mapped[int] = mapped_column(ForeignKey("pharmacies.id"), index=True)
    rating: Mapped[int] = mapped_column(Integer)
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Dispute(Base):
    __tablename__ = "disputes"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str] = mapped_column(String(32))  # expired|no_label|not_delivered|wrong_item|other
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(12), default="open", index=True)  # open|resolved|refunded
    resolution_note: Mapped[str | None] = mapped_column(Text)
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
