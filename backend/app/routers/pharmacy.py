"""MVP-2 agro-pharmacy API (TZ 7.9). Mounted only when PHARMACY_ENABLED=true."""

from __future__ import annotations

import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.geo import DISTRICT_IDS
from app.core.storage import get_storage
from app.core.text import PhoneError, normalize_phone, normalize_search
from app.db import get_db
from app.deps import api_error, get_current_user
from app.models import (
    DeliveryZone,
    Dispute,
    Order,
    Pharmacy,
    PharmacyDocument,
    PharmacyRequiredDoc,
    PharmacyStock,
    Product,
    Review,
    Treatment,
    User,
)
from app.models.pharmacy import (
    DELIVERY_MODES,
    O_ACCEPTED,
    O_CANCELLED,
    O_DELIVERED,
    O_DISPUTE,
    O_PAID_CASH,
    O_PREPARING,
    O_REJECTED,
    O_SHIPPED,
    PH_PENDING,
    PH_REJECTED,
    PH_VERIFIED,
)
from app.models.user import is_admin
from app.services.catalog import is_treatment_visible
from app.services.pharmacy import (
    OrderError,
    alternatives_for,
    create_order,
    expire_licenses,
    order_out,
    period_report,
    pharmacy_public,
    product_offers,
    product_out,
    transition,
    treatment_offers,
)

router = APIRouter(prefix="/api", tags=["pharmacy"])

DOC_TYPES = {"application/pdf", "image/jpeg", "image/png"}
MAX_DOC_BYTES = 10 * 1024 * 1024


def _order_error(exc: OrderError):
    return api_error(409, exc.code, **exc.extra)


def _district(d: str | None) -> str | None:
    if d and d not in DISTRICT_IDS:
        raise api_error(400, "invalid_district")
    return d


# ================================================================== farmer side
@router.get("/pharmacies")
def list_pharmacies(district: str | None = None, product_id: int | None = None, db: Session = Depends(get_db)):
    expire_licenses(db)
    q = select(Pharmacy).where(Pharmacy.status == PH_VERIFIED)
    if district:
        served = select(DeliveryZone.pharmacy_id).where(DeliveryZone.district == district)
        q = q.where((Pharmacy.district == district) | Pharmacy.id.in_(served))
    if product_id:
        q = q.where(Pharmacy.id.in_(select(PharmacyStock.pharmacy_id).where(
            PharmacyStock.product_id == product_id, PharmacyStock.qty > 0, PharmacyStock.is_active.is_(True))))
    return [pharmacy_public(p) for p in db.scalars(q.order_by(Pharmacy.rating_avg.desc())).all()]


@router.get("/products")
def list_products(
    q: str | None = Query(None, max_length=80),
    category: str | None = None,
    district: str | None = None,
    db: Session = Depends(get_db),
):
    expire_licenses(db)
    _district(district)
    stmt = (
        select(Product, func.min(PharmacyStock.price_uzs), func.count(PharmacyStock.id))
        .join(PharmacyStock, PharmacyStock.product_id == Product.id)
        .join(Pharmacy, Pharmacy.id == PharmacyStock.pharmacy_id)
        .where(Product.is_active.is_(True), PharmacyStock.is_active.is_(True), PharmacyStock.qty > 0,
               Pharmacy.status == PH_VERIFIED)
        .group_by(Product.id)
        .order_by(Product.name)
    )
    if category:
        stmt = stmt.where(Product.category == category)
    nq = normalize_search(q)
    out = []
    for p, min_price, n in db.execute(stmt).all():
        if nq and nq not in normalize_search(f"{p.name} {p.active_substance or ''} {p.manufacturer or ''}"):
            continue
        out.append(product_out(p) | {"min_price_uzs": min_price, "offers_count": n})
    return out


@router.get("/products/{product_id}")
def product_detail(product_id: int, db: Session = Depends(get_db)):
    p = db.get(Product, product_id)
    if p is None or not p.is_active:
        raise api_error(404, "not_found")
    return product_out(p)


@router.get("/products/{product_id}/offers")
def offers(product_id: int, district: str | None = None, fulfillment: str = "delivery", db: Session = Depends(get_db)):
    if fulfillment not in ("delivery", "pickup"):
        raise api_error(400, "invalid_fulfillment")
    return product_offers(db, product_id, _district(district), fulfillment)


@router.get("/treatments/{treatment_id}/offers")
def offers_for_treatment(
    treatment_id: int, district: str | None = None, fulfillment: str = "delivery", db: Session = Depends(get_db)
):
    t = db.get(Treatment, treatment_id)
    if t is None or not is_treatment_visible(t):  # never sell from an unapproved recommendation
        raise api_error(404, "not_found")
    return treatment_offers(db, t.id, _district(district), fulfillment)


class OrderItemIn(BaseModel):
    product_id: int
    qty: int = Field(ge=1, le=999)


class OrderIn(BaseModel):
    pharmacy_id: int
    items: list[OrderItemIn] = Field(min_length=1, max_length=30)
    fulfillment: str = "delivery"
    district: str
    address: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=32)
    payment_method: str = "cash"
    comment: str | None = Field(default=None, max_length=1000)
    diagnosis_id: int | None = None


@router.post("/orders", status_code=201)
def place_order(body: OrderIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _district(body.district)
    try:
        phone = normalize_phone(body.phone) if body.phone else user.phone
    except PhoneError:
        raise api_error(400, "invalid_phone") from None
    if not phone:  # e-mail accounts may have no phone: the pharmacy needs one to deliver
        raise api_error(400, "phone_required")
    try:
        o = create_order(db, user, body.pharmacy_id, [(i.product_id, i.qty) for i in body.items], body.fulfillment,
                         body.district, body.address, phone, body.payment_method, body.comment, body.diagnosis_id)
    except OrderError as exc:
        raise _order_error(exc) from None
    return order_out(o)


def _my_order(db: Session, order_id: int, user: User) -> Order:
    o = db.get(Order, order_id)
    if o is None or (o.user_id != user.id and not is_admin(user)):
        raise api_error(404, "not_found")
    return o


@router.get("/orders")
def my_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.id.desc()).limit(100)).all()
    return [order_out(o, with_events=False) for o in rows]


@router.get("/orders/{order_id}")
def my_order(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    o = _my_order(db, order_id, user)
    d = order_out(o)
    d["review"] = None
    r = db.scalar(select(Review).where(Review.order_id == o.id))
    if r:
        d["review"] = {"rating": r.rating, "comment": r.comment}
    dispute = db.scalar(select(Dispute).where(Dispute.order_id == o.id).order_by(Dispute.id.desc()))
    d["dispute"] = (
        {"reason": dispute.reason, "description": dispute.description, "status": dispute.status,
         "resolution_note": dispute.resolution_note}
        if dispute else None
    )
    return d


@router.get("/orders/{order_id}/alternatives")
def order_alternatives(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    o = _my_order(db, order_id, user)
    return alternatives_for(db, o)


@router.post("/orders/{order_id}/cancel")
def cancel(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    o = _my_order(db, order_id, user)
    try:
        transition(db, o, O_CANCELLED, "farmer", user.id)
    except OrderError as exc:
        raise _order_error(exc) from None
    return order_out(o)


@router.post("/orders/{order_id}/confirm-delivery")
def confirm_delivery(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    o = _my_order(db, order_id, user)
    try:
        transition(db, o, O_DELIVERED, "farmer", user.id)
    except OrderError as exc:
        raise _order_error(exc) from None
    return order_out(o)


class DisputeIn(BaseModel):
    reason: str = Field(pattern="^(expired|no_label|not_delivered|wrong_item|damaged|other)$")
    description: str | None = Field(default=None, max_length=2000)


@router.post("/orders/{order_id}/dispute")
def dispute(order_id: int, body: DisputeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    o = _my_order(db, order_id, user)
    try:
        transition(db, o, O_DISPUTE, "farmer", user.id, note=body.reason)
    except OrderError as exc:
        raise _order_error(exc) from None
    db.add(Dispute(order_id=o.id, user_id=user.id, reason=body.reason, description=body.description))
    db.commit()
    return order_out(o)


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)


@router.post("/orders/{order_id}/review")
def review(order_id: int, body: ReviewIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    o = _my_order(db, order_id, user)
    if o.status not in (O_DELIVERED, O_PAID_CASH):
        raise api_error(409, "not_delivered_yet")
    if db.scalar(select(Review).where(Review.order_id == o.id)):
        raise api_error(409, "already_reviewed")
    db.add(Review(order_id=o.id, user_id=user.id, pharmacy_id=o.pharmacy_id, rating=body.rating, comment=body.comment))
    db.flush()
    ph = db.get(Pharmacy, o.pharmacy_id)
    avg, cnt = db.execute(select(func.avg(Review.rating), func.count(Review.id)).where(Review.pharmacy_id == ph.id)).one()
    ph.rating_avg, ph.rating_count = float(avg or 0), int(cnt or 0)
    db.commit()
    return {"ok": True}


# ================================================================== pharmacy onboarding + panel
@router.get("/pharmacy/required-docs")
def required_docs(db: Session = Depends(get_db)):
    return [{"code": d.code, "title_uz": d.title_uz, "title_ru": d.title_ru, "required": d.required}
            for d in db.scalars(select(PharmacyRequiredDoc)).all()]


def _owned_pharmacy(db: Session, user: User) -> Pharmacy | None:
    return db.scalar(select(Pharmacy).where(Pharmacy.owner_user_id == user.id).order_by(Pharmacy.id.desc()))


def _panel_pharmacy(db: Session, user: User) -> Pharmacy:
    ph = _owned_pharmacy(db, user)
    if ph is None:
        raise api_error(404, "no_pharmacy")
    return ph


def pharmacy_private(ph: Pharmacy) -> dict:
    return pharmacy_public(ph) | {
        "stir": ph.stir,
        "region": ph.region,
        "license_no": ph.license_no,
        "license_valid_until": ph.license_valid_until.isoformat(),
        "status": ph.status,
        "status_note": ph.status_note,
        "commission_rate": ph.commission_rate,
        "documents": [{"id": d.id, "doc_code": d.doc_code, "filename": d.filename} for d in ph.documents],
        "zones": [{"district": z.district, "fee_uzs": z.fee_uzs, "min_order_uzs": z.min_order_uzs,
                   "eta_hours": z.eta_hours} for z in ph.zones],
        "created_at": ph.created_at.isoformat() if ph.created_at else None,
    }


@router.post("/pharmacies/apply", status_code=201)
def apply(
    name: str = Form(..., max_length=160),
    stir: str = Form(..., pattern=r"^\d{9}$"),
    address: str = Form(..., max_length=255),
    district: str = Form(...),
    phone: str = Form(...),
    work_hours: str = Form(..., max_length=80),
    license_no: str = Form(..., max_length=64),
    license_valid_until: date = Form(...),
    delivery_mode: str = Form("self"),
    lat: float | None = Form(None),
    lng: float | None = Form(None),
    doc_codes: list[str] = Form(...),
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _district(district)
    if delivery_mode not in DELIVERY_MODES:
        raise api_error(400, "invalid_delivery_mode")
    if license_valid_until < date.today():
        raise api_error(400, "license_expired")
    try:
        phone_n = normalize_phone(phone)
    except PhoneError:
        raise api_error(400, "invalid_phone") from None
    if len(doc_codes) != len(files):
        raise api_error(400, "documents_mismatch")
    required = {d.code for d in db.scalars(select(PharmacyRequiredDoc).where(PharmacyRequiredDoc.required.is_(True)))}
    known = {d.code for d in db.scalars(select(PharmacyRequiredDoc))}
    missing = required - set(doc_codes)
    if missing:
        raise api_error(400, "documents_missing", missing=sorted(missing))

    existing = _owned_pharmacy(db, user)
    if existing is not None and existing.status != PH_REJECTED:
        raise api_error(409, "already_applied")
    ph = existing or Pharmacy(owner_user_id=user.id)
    for k, v in dict(name=name.strip(), stir=stir, address=address.strip(), district=district, phone=phone_n,
                     work_hours=work_hours.strip(), license_no=license_no.strip(),
                     license_valid_until=license_valid_until, delivery_mode=delivery_mode, lat=lat, lng=lng,
                     status=PH_PENDING, status_note=None).items():
        setattr(ph, k, v)
    db.add(ph)
    db.flush()
    storage = get_storage()
    for code, f in zip(doc_codes, files, strict=True):
        if code not in known:
            raise api_error(400, "unknown_document", code=code)
        if f.content_type not in DOC_TYPES:
            raise api_error(400, "invalid_document_type", code=code)
        data = f.file.read(MAX_DOC_BYTES + 1)
        if len(data) > MAX_DOC_BYTES:
            raise api_error(413, "document_too_large", code=code)
        ext = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png"}[f.content_type]
        key = storage.put(f"pharmacy_docs/{ph.id}", data, ext, f.content_type)
        ph.documents.append(PharmacyDocument(doc_code=code, storage_key=key, filename=(f.filename or code)[:255],
                                             content_type=f.content_type))
    db.commit()
    return pharmacy_private(ph)


@router.get("/pharmacy/me")
def my_pharmacy(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    expire_licenses(db)
    return pharmacy_private(_panel_pharmacy(db, user))


class PharmacyUpdateIn(BaseModel):
    phone: str | None = None
    work_hours: str | None = Field(default=None, max_length=80)
    delivery_mode: str | None = None
    lat: float | None = None
    lng: float | None = None


@router.put("/pharmacy/me")
def update_my_pharmacy(body: PharmacyUpdateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ph = _panel_pharmacy(db, user)
    data = body.model_dump(exclude_unset=True)
    if "delivery_mode" in data and data["delivery_mode"] not in DELIVERY_MODES:
        raise api_error(400, "invalid_delivery_mode")
    if data.get("phone"):
        try:
            data["phone"] = normalize_phone(data["phone"])
        except PhoneError:
            raise api_error(400, "invalid_phone") from None
    for k, v in data.items():
        if v is not None or k in ("lat", "lng"):
            setattr(ph, k, v)
    db.commit()
    return pharmacy_private(ph)


@router.get("/pharmacy/orders")
def pharmacy_orders(status: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ph = _panel_pharmacy(db, user)
    q = select(Order).where(Order.pharmacy_id == ph.id)  # a pharmacy sees only its own orders (TZ 9)
    if status:
        q = q.where(Order.status.in_(status.split(",")))
    return [order_out(o) for o in db.scalars(q.order_by(Order.id.desc()).limit(200)).all()]


def _pharmacy_order(db: Session, user: User, order_id: int) -> Order:
    ph = _panel_pharmacy(db, user)
    o = db.get(Order, order_id)
    if o is None or o.pharmacy_id != ph.id:
        raise api_error(404, "not_found")
    return o


class NoteIn(BaseModel):
    note: str | None = Field(default=None, max_length=1000)


@router.post("/pharmacy/orders/{order_id}/accept")
def accept(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    o = _pharmacy_order(db, user, order_id)
    try:
        transition(db, o, O_ACCEPTED, "pharmacy", user.id)
    except OrderError as exc:
        raise _order_error(exc) from None
    return order_out(o)


@router.post("/pharmacy/orders/{order_id}/reject")
def reject(order_id: int, body: NoteIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    o = _pharmacy_order(db, user, order_id)
    try:
        transition(db, o, O_REJECTED, "pharmacy", user.id, note=body.note)
    except OrderError as exc:
        raise _order_error(exc) from None
    return order_out(o)


class StatusIn(BaseModel):
    status: str = Field(pattern=f"^({O_PREPARING}|{O_SHIPPED}|{O_PAID_CASH})$")
    note: str | None = Field(default=None, max_length=1000)


@router.post("/pharmacy/orders/{order_id}/status")
def set_status(order_id: int, body: StatusIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    o = _pharmacy_order(db, user, order_id)
    try:
        transition(db, o, body.status, "pharmacy", user.id, note=body.note)
    except OrderError as exc:
        raise _order_error(exc) from None
    return order_out(o)


@router.get("/pharmacy/catalog")
def catalog(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """All registered products a pharmacy can put on stock (each has a registry number)."""
    _panel_pharmacy(db, user)
    return [product_out(p) for p in db.scalars(select(Product).where(Product.is_active.is_(True)).order_by(Product.name))]


@router.get("/pharmacy/stock")
def stock(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ph = _panel_pharmacy(db, user)
    rows = db.scalars(select(PharmacyStock).where(PharmacyStock.pharmacy_id == ph.id)).all()
    return [{"id": s.id, "product": product_out(s.product), "price_uzs": s.price_uzs, "qty": s.qty,
             "is_active": s.is_active, "updated_at": s.updated_at.isoformat() if s.updated_at else None} for s in rows]


class StockIn(BaseModel):
    product_id: int
    price_uzs: int = Field(ge=0, le=100_000_000)
    qty: int = Field(ge=0, le=1_000_000)
    is_active: bool = True


def _upsert_stock(db: Session, ph: Pharmacy, product_id: int, price: int, qty: int, active: bool = True) -> None:
    s = db.scalar(select(PharmacyStock).where(PharmacyStock.pharmacy_id == ph.id, PharmacyStock.product_id == product_id))
    if s is None:
        s = PharmacyStock(pharmacy_id=ph.id, product_id=product_id)
        db.add(s)
    s.price_uzs, s.qty, s.is_active = price, qty, active


@router.put("/pharmacy/stock")
def put_stock(body: list[StockIn], user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ph = _panel_pharmacy(db, user)
    for row in body:
        p = db.get(Product, row.product_id)
        if p is None or not p.registry_no:
            raise api_error(400, "unknown_product", product_id=row.product_id)
        _upsert_stock(db, ph, p.id, row.price_uzs, row.qty, row.is_active)
    db.commit()
    return stock(user, db)


@router.post("/pharmacy/stock/import")
def import_stock(file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """CSV columns: name, registry_no, price, qty (TZ 7.7). Rows without registry_no are rejected (TZ 7.3)."""
    ph = _panel_pharmacy(db, user)
    raw = file.file.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024:
        raise api_error(413, "file_too_large")
    text = raw.decode("utf-8-sig", errors="replace")
    sample = text[:2048]
    delimiter = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    fields = {(f or "").strip().lower() for f in (reader.fieldnames or [])}
    if not {"name", "registry_no", "price", "qty"} <= fields:
        raise api_error(400, "csv_columns_required", required=["name", "registry_no", "price", "qty"])
    created = updated = 0
    errors = []
    for i, row in enumerate(reader, start=2):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        reg = r.get("registry_no", "")
        if not reg:
            errors.append({"row": i, "error": "registry_no_required"})
            continue
        try:
            price = int(float(r.get("price", "").replace(" ", "").replace(",", ".")))
            qty = int(float(r.get("qty", "").replace(" ", "").replace(",", ".")))
            if price < 0 or qty < 0:
                raise ValueError
        except ValueError:
            errors.append({"row": i, "error": "invalid_number"})
            continue
        p = db.scalar(select(Product).where(Product.registry_no == reg))
        if p is None:
            if not r.get("name"):
                errors.append({"row": i, "error": "name_required"})
                continue
            p = Product(name=r["name"][:160], registry_no=reg[:64], category="other")
            db.add(p)
            db.flush()
            created += 1
        _upsert_stock(db, ph, p.id, price, qty)
        updated += 1
    db.commit()
    return {"rows_updated": updated, "products_created": created, "errors": errors}


class ZoneIn(BaseModel):
    district: str
    fee_uzs: int = Field(ge=0, le=10_000_000)
    min_order_uzs: int = Field(ge=0, le=100_000_000)
    eta_hours: int = Field(ge=1, le=720)


@router.put("/pharmacy/zones")
def put_zones(body: list[ZoneIn], user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ph = _panel_pharmacy(db, user)
    seen = set()
    for z in body:
        _district(z.district)
        if z.district in seen:
            raise api_error(400, "duplicate_district", district=z.district)
        seen.add(z.district)
    ph.zones.clear()
    db.flush()
    for z in body:
        ph.zones.append(DeliveryZone(district=z.district, fee_uzs=z.fee_uzs, min_order_uzs=z.min_order_uzs,
                                     eta_hours=z.eta_hours))
    db.commit()
    return pharmacy_private(ph)


@router.get("/pharmacy/reports")
def reports(d_from: date = Query(..., alias="from"), d_to: date = Query(..., alias="to"),
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ph = _panel_pharmacy(db, user)
    rows = period_report(db, ph.id, d_from, d_to)
    summary = rows[0] if rows else {"pharmacy_id": ph.id, "orders_count": 0, "gross_uzs": 0, "platform_fee_uzs": 0,
                                    "amount_uzs": 0, "cash_uzs": 0}
    by_status = dict(db.execute(select(Order.status, func.count()).where(Order.pharmacy_id == ph.id)
                                .group_by(Order.status)).all())
    reviews = db.scalars(select(Review).where(Review.pharmacy_id == ph.id).order_by(Review.id.desc()).limit(20)).all()
    return {
        "period": {"from": d_from.isoformat(), "to": d_to.isoformat()},
        "summary": summary,
        "orders_by_status": by_status,
        "rating_avg": round(ph.rating_avg or 0, 2),
        "rating_count": ph.rating_count,
        "reviews": [{"rating": r.rating, "comment": r.comment, "created_at": r.created_at.isoformat()} for r in reviews],
    }
