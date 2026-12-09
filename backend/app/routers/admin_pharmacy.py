"""Admin side of MVP-2: pharmacy verification, product catalog, disputes, orders, payouts."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.storage import get_storage
from app.db import get_db, utcnow
from app.deps import api_error, require_roles
from app.models import Dispute, Order, Payout, Pharmacy, PharmacyDocument, PharmacyRequiredDoc, Product, User
from app.models.pharmacy import (
    O_REFUNDED,
    O_RESOLVED,
    PH_REJECTED,
    PH_SUSPENDED,
    PH_VERIFIED,
    PRODUCT_CATEGORIES,
)
from app.models.user import ROLE_ADMIN, ROLE_FARMER, ROLE_PHARMACY_OWNER
from app.routers.pharmacy import pharmacy_private
from app.services.audit import audit
from app.services.pharmacy import (
    OrderError,
    expire_licenses,
    generate_payouts,
    order_out,
    product_out,
    transition,
)

router = APIRouter(prefix="/api/admin", tags=["admin-pharmacy"])
admin_only = require_roles(ROLE_ADMIN)


# ---------------------------------------------------------------- pharmacies
@router.get("/pharmacies")
def pharmacies(status: str | None = None, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    expire_licenses(db)
    q = select(Pharmacy)
    if status:
        q = q.where(Pharmacy.status == status)
    return [pharmacy_private(p) for p in db.scalars(q.order_by(Pharmacy.id.desc())).all()]


@router.get("/pharmacies/{pharmacy_id}")
def pharmacy(pharmacy_id: int, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    p = db.get(Pharmacy, pharmacy_id)
    if p is None:
        raise api_error(404, "not_found")
    owner = db.get(User, p.owner_user_id)
    return pharmacy_private(p) | {"owner": {"id": owner.id, "email": owner.email, "phone": owner.phone, "name": owner.name} if owner else None}


@router.get("/pharmacies/{pharmacy_id}/documents/{doc_id}")
def document(pharmacy_id: int, doc_id: int, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    d = db.get(PharmacyDocument, doc_id)
    if d is None or d.pharmacy_id != pharmacy_id:
        raise api_error(404, "not_found")
    return Response(content=get_storage().get(d.storage_key), media_type=d.content_type,
                    headers={"Content-Disposition": f'inline; filename="{d.filename}"', "Cache-Control": "private"})


class NoteIn(BaseModel):
    note: str | None = Field(default=None, max_length=1000)


def _set_status(db: Session, pharmacy_id: int, status: str, admin: User, note: str | None) -> dict:
    p = db.get(Pharmacy, pharmacy_id)
    if p is None:
        raise api_error(404, "not_found")
    if status == PH_VERIFIED and p.license_valid_until < date.today():
        raise api_error(400, "license_expired")
    p.status, p.status_note = status, note
    owner = db.get(User, p.owner_user_id)
    if status == PH_VERIFIED:
        p.verified_by, p.verified_at = admin.id, utcnow()
        if owner and owner.role == ROLE_FARMER:
            owner.role = ROLE_PHARMACY_OWNER
    audit(db, admin, f"pharmacy.{status}", "pharmacy", p.id, note=note)
    db.commit()
    return pharmacy_private(p)


@router.post("/pharmacies/{pharmacy_id}/verify")
def verify(pharmacy_id: int, body: NoteIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    return _set_status(db, pharmacy_id, PH_VERIFIED, me, body.note)


@router.post("/pharmacies/{pharmacy_id}/reject")
def reject(pharmacy_id: int, body: NoteIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    return _set_status(db, pharmacy_id, PH_REJECTED, me, body.note)


@router.post("/pharmacies/{pharmacy_id}/suspend")
def suspend(pharmacy_id: int, body: NoteIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    return _set_status(db, pharmacy_id, PH_SUSPENDED, me, body.note)


class CommissionIn(BaseModel):
    rate: float | None = Field(default=None, ge=0, le=0.5)


@router.put("/pharmacies/{pharmacy_id}/commission")
def set_commission(pharmacy_id: int, body: CommissionIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    p = db.get(Pharmacy, pharmacy_id)
    if p is None:
        raise api_error(404, "not_found")
    p.commission_rate = body.rate
    audit(db, me, "pharmacy.commission", "pharmacy", p.id, rate=body.rate)
    db.commit()
    return pharmacy_private(p)


# ---------------------------------------------------------------- required docs config (lawyer decides)
class RequiredDocIn(BaseModel):
    code: str = Field(pattern=r"^[a-z0-9_]{2,32}$")
    title_uz: str = Field(max_length=200)
    title_ru: str | None = Field(default=None, max_length=200)
    required: bool = True


@router.put("/required-docs")
def put_required_docs(body: list[RequiredDocIn], me: User = Depends(admin_only), db: Session = Depends(get_db)):
    for d in db.scalars(select(PharmacyRequiredDoc)).all():
        db.delete(d)
    db.flush()
    for d in body:
        db.add(PharmacyRequiredDoc(**d.model_dump()))
    audit(db, me, "settings.required_docs", codes=[d.code for d in body])
    db.commit()
    return [d.model_dump() for d in body]


# ---------------------------------------------------------------- products (registry_no mandatory)
class ProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    registry_no: str = Field(min_length=1, max_length=64)
    active_substance: str | None = Field(default=None, max_length=200)
    manufacturer: str | None = Field(default=None, max_length=160)
    pack_size: str | None = Field(default=None, max_length=60)
    category: str = "other"
    image_url: str | None = Field(default=None, max_length=500)
    is_active: bool = True


@router.get("/products")
def products(_: User = Depends(admin_only), db: Session = Depends(get_db)):
    return [product_out(p) for p in db.scalars(select(Product).order_by(Product.name)).all()]


def _check_product(db: Session, body: ProductIn, product_id: int | None = None) -> None:
    if not body.registry_no.strip():
        raise api_error(400, "registry_no_required")  # TZ 7.3
    if body.category not in PRODUCT_CATEGORIES:
        raise api_error(400, "invalid_category")
    other = db.scalar(select(Product).where(Product.registry_no == body.registry_no.strip()))
    if other is not None and other.id != product_id:
        raise api_error(409, "registry_no_exists")


@router.post("/products", status_code=201)
def create_product(body: ProductIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    _check_product(db, body)
    p = Product(**(body.model_dump() | {"registry_no": body.registry_no.strip()}))
    db.add(p)
    db.flush()
    audit(db, me, "product.create", "product", p.id, registry_no=p.registry_no)
    db.commit()
    return product_out(p)


@router.put("/products/{product_id}")
def update_product(product_id: int, body: ProductIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    p = db.get(Product, product_id)
    if p is None:
        raise api_error(404, "not_found")
    _check_product(db, body, product_id)
    for k, v in (body.model_dump() | {"registry_no": body.registry_no.strip()}).items():
        setattr(p, k, v)
    audit(db, me, "product.update", "product", p.id, registry_no=p.registry_no, is_active=p.is_active)
    db.commit()
    return product_out(p)


# ---------------------------------------------------------------- orders / disputes
@router.get("/orders")
def orders(status: str | None = None, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    q = select(Order)
    if status:
        q = q.where(Order.status.in_(status.split(",")))
    return [order_out(o) for o in db.scalars(q.order_by(Order.id.desc()).limit(300)).all()]


@router.get("/disputes")
def disputes(status: str = "open", _: User = Depends(admin_only), db: Session = Depends(get_db)):
    rows = db.scalars(select(Dispute).where(Dispute.status == status).order_by(Dispute.id.desc())).all()
    out = []
    for d in rows:
        o = db.get(Order, d.order_id)
        out.append({"id": d.id, "reason": d.reason, "description": d.description, "status": d.status,
                    "resolution_note": d.resolution_note, "created_at": d.created_at.isoformat(),
                    "order": order_out(o) if o else None})
    return out


class ResolveIn(BaseModel):
    resolution: str = Field(pattern="^(resolved|refunded)$")
    note: str | None = Field(default=None, max_length=2000)


@router.post("/disputes/{dispute_id}/resolve")
def resolve(dispute_id: int, body: ResolveIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    d = db.get(Dispute, dispute_id)
    if d is None or d.status != "open":
        raise api_error(404, "not_found")
    o = db.get(Order, d.order_id)
    try:
        transition(db, o, O_RESOLVED if body.resolution == "resolved" else O_REFUNDED, "admin", me.id, note=body.note)
    except OrderError as exc:
        raise api_error(409, exc.code, **exc.extra) from None
    d.status, d.resolution_note, d.resolved_by, d.resolved_at = body.resolution, body.note, me.id, utcnow()
    audit(db, me, "dispute.resolve", "order", d.order_id, resolution=body.resolution)
    db.commit()
    return {"id": d.id, "status": d.status}


# ---------------------------------------------------------------- payouts (weekly settlement report)
def _payout_out(p: Payout, names: dict[int, str]) -> dict:
    return {"id": p.id, "pharmacy_id": p.pharmacy_id, "pharmacy_name": names.get(p.pharmacy_id),
            "period_from": p.period_from.isoformat(), "period_to": p.period_to.isoformat(),
            "orders_count": p.orders_count, "gross_uzs": p.gross_uzs, "platform_fee_uzs": p.platform_fee_uzs,
            "amount_uzs": p.amount_uzs, "status": p.status, "paid_at": p.paid_at.isoformat() if p.paid_at else None}


@router.get("/payouts")
def payouts(d_from: date | None = Query(None, alias="from"), d_to: date | None = Query(None, alias="to"),
            _: User = Depends(admin_only), db: Session = Depends(get_db)):
    q = select(Payout)
    if d_from:
        q = q.where(Payout.period_from >= d_from)
    if d_to:
        q = q.where(Payout.period_to <= d_to)
    names = {p.id: p.name for p in db.scalars(select(Pharmacy)).all()}
    return [_payout_out(p, names) for p in db.scalars(q.order_by(Payout.period_from.desc(), Payout.id)).all()]


class PeriodIn(BaseModel):
    period_from: date
    period_to: date


@router.post("/payouts/generate")
def gen_payouts(body: PeriodIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    if body.period_to < body.period_from:
        raise api_error(400, "invalid_period")
    created = generate_payouts(db, body.period_from, body.period_to)
    audit(db, me, "payout.generate", period=f"{body.period_from}..{body.period_to}")
    db.commit()
    names = {p.id: p.name for p in db.scalars(select(Pharmacy)).all()}
    return [_payout_out(p, names) for p in created]


@router.post("/payouts/{payout_id}/mark-paid")
def mark_paid(payout_id: int, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    p = db.get(Payout, payout_id)
    if p is None:
        raise api_error(404, "not_found")
    p.status, p.paid_at = "paid", utcnow()
    audit(db, me, "payout.mark_paid", "payout", p.id, amount_uzs=p.amount_uzs)
    db.commit()
    return _payout_out(p, {})
