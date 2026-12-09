"""Agro-pharmacy business rules (TZ 7): offers, order state machine, stock reservation, commission,
auto-reject on timeout, license expiry, weekly payouts."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.geo import distance_km
from app.db import utcnow
from app.models import (
    DeliveryZone,
    Order,
    OrderEvent,
    OrderItem,
    Payment,
    Payout,
    Pharmacy,
    PharmacyStock,
    Product,
    ProductAnalog,
    TreatmentProduct,
    User,
)
from app.models.pharmacy import (
    O_ACCEPTED,
    O_AWAITING_PAYMENT,
    O_CANCELLED,
    O_CREATED,
    O_DELIVERED,
    O_DISPUTE,
    O_PAID,
    O_PAID_CASH,
    O_PREPARING,
    O_REFUNDED,
    O_REJECTED,
    O_RESOLVED,
    O_SHIPPED,
    PH_SUSPENDED,
    PH_VERIFIED,
)
from app.services import runtime_settings as rs

# Allowed transitions -> who may perform them (TZ 7.4)
TRANSITIONS: dict[tuple[str, str], set[str]] = {
    (O_CREATED, O_ACCEPTED): {"pharmacy"},
    (O_CREATED, O_REJECTED): {"pharmacy", "system"},
    (O_CREATED, O_CANCELLED): {"farmer", "admin"},
    (O_CREATED, O_AWAITING_PAYMENT): {"system"},
    (O_AWAITING_PAYMENT, O_PAID): {"system"},
    (O_AWAITING_PAYMENT, O_CANCELLED): {"farmer", "system", "admin"},
    (O_PAID, O_ACCEPTED): {"pharmacy"},
    (O_PAID, O_REJECTED): {"pharmacy", "system"},
    (O_PAID, O_CANCELLED): {"farmer", "admin"},
    (O_ACCEPTED, O_PREPARING): {"pharmacy"},
    (O_PREPARING, O_SHIPPED): {"pharmacy"},
    (O_SHIPPED, O_DELIVERED): {"farmer", "admin"},
    (O_DELIVERED, O_PAID_CASH): {"pharmacy", "admin"},
    (O_DELIVERED, O_DISPUTE): {"farmer"},
    (O_PAID_CASH, O_DISPUTE): {"farmer"},
    (O_DISPUTE, O_RESOLVED): {"admin"},
    (O_DISPUTE, O_REFUNDED): {"admin"},
}
COMPLETED = (O_PAID_CASH, O_RESOLVED)  # counted in payouts / revenue


class OrderError(Exception):
    def __init__(self, code: str, **extra):
        super().__init__(code)
        self.code = code
        self.extra = extra


# ------------------------------------------------------------------ pharmacies
def expire_licenses(db: Session) -> int:
    """TZ 7.2: a verified pharmacy whose license expired is suspended automatically."""
    res = db.execute(
        update(Pharmacy)
        .where(Pharmacy.status == PH_VERIFIED, Pharmacy.license_valid_until < date.today())
        .values(status=PH_SUSPENDED, status_note="license_expired")
    )
    db.commit()
    return res.rowcount or 0


def is_active_pharmacy(p: Pharmacy | None) -> bool:
    return p is not None and p.status == PH_VERIFIED and p.license_valid_until >= date.today()


def commission_rate_for(p: Pharmacy, category: str) -> float:
    s = get_settings()
    if p.commission_rate is not None:
        return p.commission_rate
    return s.commission_override_map.get(category, rs.get("commission_rate"))


# ------------------------------------------------------------------ offers
def product_offers(db: Session, product_id: int, district: str | None, fulfillment: str = "delivery") -> list[dict]:
    expire_licenses(db)
    rows = db.execute(
        select(PharmacyStock, Pharmacy)
        .join(Pharmacy, PharmacyStock.pharmacy_id == Pharmacy.id)
        .where(
            PharmacyStock.product_id == product_id,
            PharmacyStock.is_active.is_(True),
            PharmacyStock.qty > 0,
            Pharmacy.status == PH_VERIFIED,  # unverified pharmacies are never listed (TZ 7.2)
        )
    ).all()
    zones = {
        (z.pharmacy_id, z.district): z
        for z in db.scalars(select(DeliveryZone).where(DeliveryZone.district == district)).all()
    } if district else {}
    offers = []
    for stock, ph in rows:
        if not is_active_pharmacy(ph):
            continue
        zone = zones.get((ph.id, district)) if ph.delivery_mode in ("self", "partner") else None
        can_deliver = zone is not None
        if fulfillment == "delivery" and not can_deliver:
            continue
        offers.append(
            {
                "pharmacy": pharmacy_public(ph),
                "stock_id": stock.id,
                "product_id": product_id,
                "price_uzs": stock.price_uzs,
                "qty_available": stock.qty,
                "can_deliver": can_deliver,
                "delivery_fee_uzs": zone.fee_uzs if zone else None,
                "min_order_uzs": zone.min_order_uzs if zone else None,
                "eta_hours": zone.eta_hours if zone else None,
                "distance_km": distance_km(district, ph.lat, ph.lng),
            }
        )
    offers.sort(
        key=lambda o: (
            o["price_uzs"] + (o["delivery_fee_uzs"] or 0),
            o["distance_km"] if o["distance_km"] is not None else 9_999,
        )
    )
    return offers


def treatment_offers(db: Session, treatment_id: int, district: str | None, fulfillment: str) -> list[dict]:
    """Treatment -> linked products -> offers. If nobody sells them: agronomist-approved analogs."""
    product_ids = list(db.scalars(select(TreatmentProduct.product_id).where(TreatmentProduct.treatment_id == treatment_id)))
    products = {p.id: p for p in db.scalars(select(Product).where(Product.id.in_(product_ids), Product.is_active.is_(True)))}
    result = []
    for pid, p in products.items():
        offers = product_offers(db, pid, district, fulfillment)
        if offers:
            result.append({"product": product_out(p), "is_analog": False, "analog_of": None, "offers": offers})
    if result:
        return result
    analogs = db.scalars(
        select(ProductAnalog).where(ProductAnalog.product_id.in_(product_ids), ProductAnalog.approved_by.is_not(None))
    ).all()
    for a in analogs:
        q = db.get(Product, a.analog_product_id)
        if q is None or not q.is_active:
            continue
        offers = product_offers(db, q.id, district, fulfillment)
        if offers:
            orig = products.get(a.product_id)
            result.append({"product": product_out(q), "is_analog": True, "analog_of": product_out(orig) if orig else None,
                           "offers": offers})
    return result


# ------------------------------------------------------------------ orders
def create_order(
    db: Session,
    user: User,
    pharmacy_id: int,
    items: list[tuple[int, int]],
    fulfillment: str,
    district: str,
    address: str | None,
    phone: str,
    payment_method: str = "cash",
    comment: str | None = None,
    diagnosis_id: int | None = None,
) -> Order:
    expire_licenses(db)
    ph = db.get(Pharmacy, pharmacy_id)
    if not is_active_pharmacy(ph):
        raise OrderError("pharmacy_unavailable")
    assert ph is not None
    if payment_method != "cash":
        raise OrderError("payment_method_unavailable")  # Click/Payme: next stage (TZ 7.5)
    if fulfillment not in ("delivery", "pickup"):
        raise OrderError("invalid_fulfillment")
    if not items:
        raise OrderError("empty_order")

    zone = None
    if fulfillment == "delivery":
        if ph.delivery_mode not in ("self", "partner"):
            raise OrderError("delivery_unavailable")
        zone = db.scalar(select(DeliveryZone).where(DeliveryZone.pharmacy_id == ph.id, DeliveryZone.district == district))
        if zone is None:
            raise OrderError("district_not_served")
        if not (address or "").strip():
            raise OrderError("address_required")

    order = Order(
        user_id=user.id,
        pharmacy_id=ph.id,
        status=O_CREATED,
        fulfillment=fulfillment,
        payment_method=payment_method,
        district=district,
        address=(address or "").strip() or None,
        phone=phone,
        comment=comment,
        diagnosis_id=diagnosis_id,
        delivery_fee_uzs=0,
        accept_deadline=utcnow() + timedelta(minutes=rs.get("order_accept_timeout_min")),
    )
    subtotal = fee = 0.0
    merged: dict[int, int] = defaultdict(int)
    for pid, qty in items:
        if qty <= 0 or qty > 999:
            raise OrderError("invalid_qty", product_id=pid)
        merged[pid] += qty
    for pid, qty in merged.items():
        stock = db.scalar(select(PharmacyStock).where(PharmacyStock.pharmacy_id == ph.id, PharmacyStock.product_id == pid))
        product = db.get(Product, pid)
        if stock is None or product is None or not stock.is_active or not product.is_active:
            raise OrderError("product_unavailable", product_id=pid)
        if not product.registry_no:
            raise OrderError("product_unavailable", product_id=pid)  # never sold without registry number
        if stock.qty < qty:
            raise OrderError("insufficient_stock", product_id=pid, available=stock.qty)
        order.items.append(OrderItem(product_id=pid, name=product.name, registry_no=product.registry_no, qty=qty,
                                     price_uzs=stock.price_uzs))
        line = stock.price_uzs * qty
        subtotal += line
        fee += line * commission_rate_for(ph, product.category)
    if zone is not None:
        if subtotal < zone.min_order_uzs:
            raise OrderError("below_min_order", min_order_uzs=zone.min_order_uzs)
        order.delivery_fee_uzs = zone.fee_uzs
        order.eta_hours = zone.eta_hours
    order.subtotal_uzs = int(round(subtotal))
    order.platform_fee_uzs = int(round(fee))
    order.commission_rate = round(fee / subtotal, 4) if subtotal else 0.0
    order.pharmacy_payout_uzs = order.subtotal_uzs - order.platform_fee_uzs + order.delivery_fee_uzs
    order.events.append(OrderEvent(status=O_CREATED, actor_id=user.id))
    db.add(order)
    db.flush()
    db.add(Payment(order_id=order.id, provider=payment_method, status="pending",
                   amount_uzs=order.subtotal_uzs + order.delivery_fee_uzs))
    db.commit()
    return order


def transition(db: Session, order: Order, to: str, actor_kind: str, actor_id: int | None, note: str | None = None) -> Order:
    allowed = TRANSITIONS.get((order.status, to))
    if not allowed or actor_kind not in allowed:
        raise OrderError("invalid_transition", current=order.status, to=to)
    if to == O_ACCEPTED:
        ph = db.get(Pharmacy, order.pharmacy_id)
        if not is_active_pharmacy(ph):
            raise OrderError("pharmacy_not_verified")  # TZ 9 test: unverified pharmacy cannot accept
        _reserve_stock(db, order)
        order.accepted_at = utcnow()
    if to == O_DELIVERED:
        order.delivered_at = utcnow()
    if to == O_PAID_CASH:
        for p in db.scalars(select(Payment).where(Payment.order_id == order.id)):
            p.status = "paid"
    if to == O_REFUNDED:
        for p in db.scalars(select(Payment).where(Payment.order_id == order.id)):
            p.status = "refunded"
    order.status = to
    order.events.append(OrderEvent(status=to, actor_id=actor_id, note=note))
    db.commit()
    return order


def _reserve_stock(db: Session, order: Order) -> None:
    """TZ 7.4: stock is reserved when the pharmacy accepts the order."""
    for item in order.items:
        stock = db.scalar(
            select(PharmacyStock)
            .where(PharmacyStock.pharmacy_id == order.pharmacy_id, PharmacyStock.product_id == item.product_id)
            .with_for_update()
        )
        if stock is None or stock.qty < item.qty:
            db.rollback()
            raise OrderError("insufficient_stock", product_id=item.product_id)
        stock.qty -= item.qty


def auto_reject_expired(db: Session, now: datetime | None = None) -> list[int]:
    """Orders not accepted within ORDER_ACCEPT_TIMEOUT_MIN are rejected; the farmer is offered other pharmacies."""
    now = now or utcnow()
    rows = db.scalars(select(Order).where(Order.status.in_([O_CREATED, O_PAID]), Order.accept_deadline.is_not(None))).all()
    done = []
    for o in rows:
        deadline = o.accept_deadline if o.accept_deadline.tzinfo else o.accept_deadline.replace(tzinfo=now.tzinfo)
        if deadline < now:
            transition(db, o, O_REJECTED, "system", None, note="auto_timeout")
            done.append(o.id)
    return done


def alternatives_for(db: Session, order: Order) -> list[dict]:
    out = []
    for item in order.items:
        offers = [o for o in product_offers(db, item.product_id, order.district, order.fulfillment)
                  if o["pharmacy"]["id"] != order.pharmacy_id]
        out.append({"product_id": item.product_id, "name": item.name, "qty": item.qty, "offers": offers[:5]})
    return out


# ------------------------------------------------------------------ payouts / reports
def period_report(db: Session, pharmacy_id: int | None, d_from: date, d_to: date) -> list[dict]:
    start = datetime.combine(d_from, datetime.min.time()).replace(tzinfo=utcnow().tzinfo)
    end = datetime.combine(d_to + timedelta(days=1), datetime.min.time()).replace(tzinfo=utcnow().tzinfo)
    q = select(Order).where(Order.status.in_(COMPLETED), Order.created_at >= start, Order.created_at < end)
    if pharmacy_id is not None:
        q = q.where(Order.pharmacy_id == pharmacy_id)
    agg: dict[int, dict] = {}
    for o in db.scalars(q):
        a = agg.setdefault(o.pharmacy_id, {"pharmacy_id": o.pharmacy_id, "orders_count": 0, "gross_uzs": 0,
                                            "platform_fee_uzs": 0, "amount_uzs": 0, "cash_uzs": 0})
        gross = o.subtotal_uzs + o.delivery_fee_uzs
        a["orders_count"] += 1
        a["gross_uzs"] += gross
        a["platform_fee_uzs"] += o.platform_fee_uzs
        a["amount_uzs"] += o.pharmacy_payout_uzs
        if o.payment_method == "cash":
            a["cash_uzs"] += gross  # cash stays with the pharmacy; it owes platform_fee instead
    return list(agg.values())


def generate_payouts(db: Session, d_from: date, d_to: date) -> list[Payout]:
    created = []
    for row in period_report(db, None, d_from, d_to):
        exists = db.scalar(select(Payout).where(Payout.pharmacy_id == row["pharmacy_id"], Payout.period_from == d_from,
                                                Payout.period_to == d_to))
        if exists:
            continue
        p = Payout(pharmacy_id=row["pharmacy_id"], period_from=d_from, period_to=d_to,
                   orders_count=row["orders_count"], gross_uzs=row["gross_uzs"],
                   platform_fee_uzs=row["platform_fee_uzs"], amount_uzs=row["amount_uzs"])
        db.add(p)
        created.append(p)
    db.commit()
    return created


def last_full_week(today: date | None = None) -> tuple[date, date]:
    today = today or date.today()
    monday = today - timedelta(days=today.weekday())
    return monday - timedelta(days=7), monday - timedelta(days=1)


# ------------------------------------------------------------------ serializers
def pharmacy_public(p: Pharmacy) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "address": p.address,
        "district": p.district,
        "phone": p.phone,
        "work_hours": p.work_hours,
        "delivery_mode": p.delivery_mode,
        "rating_avg": round(p.rating_avg or 0, 2),
        "rating_count": p.rating_count,
        "lat": p.lat,
        "lng": p.lng,
    }


def product_out(p: Product) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "active_substance": p.active_substance,
        "manufacturer": p.manufacturer,
        "pack_size": p.pack_size,
        "registry_no": p.registry_no,
        "category": p.category,
        "image_url": p.image_url,
        "is_active": p.is_active,
    }


def order_out(o: Order, with_events: bool = True) -> dict:
    d = {
        "id": o.id,
        "status": o.status,
        "pharmacy": pharmacy_public(o.pharmacy) if o.pharmacy else None,
        "fulfillment": o.fulfillment,
        "payment_method": o.payment_method,
        "subtotal_uzs": o.subtotal_uzs,
        "delivery_fee_uzs": o.delivery_fee_uzs,
        "total_uzs": o.subtotal_uzs + o.delivery_fee_uzs,
        "platform_fee_uzs": o.platform_fee_uzs,
        "pharmacy_payout_uzs": o.pharmacy_payout_uzs,
        "commission_rate": o.commission_rate,
        "address": o.address,
        "district": o.district,
        "phone": o.phone,
        "comment": o.comment,
        "eta_hours": o.eta_hours,
        "diagnosis_id": o.diagnosis_id,
        "accept_deadline": o.accept_deadline.isoformat() if o.accept_deadline else None,
        "created_at": o.created_at.isoformat() if o.created_at else None,
        "items": [
            {"product_id": i.product_id, "name": i.name, "registry_no": i.registry_no, "qty": i.qty,
             "price_uzs": i.price_uzs}
            for i in o.items
        ],
    }
    if with_events:
        d["events"] = [
            {"status": e.status, "actor_id": e.actor_id, "note": e.note,
             "created_at": e.created_at.isoformat() if e.created_at else None}
            for e in o.events
        ]
    return d
