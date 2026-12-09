"""Admin (admin + superadmin): users/roles, overview, analytics and pilot metrics (always mounted)."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.text import EmailError, mask_email, normalize_email
from app.db import get_db, utcnow
from app.deps import api_error, require_roles
from app.engines.keypool import KeyPool
from app.models import Diagnosis, DiagnosisFeedback, Disease, Order, OrderEvent, Pharmacy, User
from app.models.pharmacy import O_ACCEPTED, O_DELIVERED, O_DISPUTE, O_REFUNDED, O_RESOLVED
from app.models.user import ADMIN_ROLES, ROLE_ADMIN, ROLE_FARMER, ROLE_SUPERADMIN, ROLES
from app.serializers import user_out
from app.services.audit import audit

router = APIRouter(prefix="/api/admin", tags=["admin"])
admin_only = require_roles(ROLE_ADMIN)


@router.get("/overview")
def overview(_: User = Depends(admin_only), db: Session = Depends(get_db)):
    def grouped(col, model):
        return dict(db.execute(select(col, func.count()).select_from(model).group_by(col)).all())

    out = {
        "users_by_role": grouped(User.role, User),
        "diagnoses_by_outcome": grouped(Diagnosis.outcome, Diagnosis),
        "diagnoses_by_engine": grouped(Diagnosis.engine, Diagnosis),
        "needs_review": db.scalar(select(func.count(Diagnosis.id)).where(Diagnosis.needs_review.is_(True))),
        "cache_hits": db.scalar(select(func.count(Diagnosis.id)).where(Diagnosis.cache_hit.is_(True))),
        "avg_latency_ms": db.scalar(select(func.avg(Diagnosis.latency_ms)).where(Diagnosis.cache_hit.is_(False))),
        "feedback_by_verdict": grouped(DiagnosisFeedback.verdict, DiagnosisFeedback),
        "pharmacy_enabled": get_settings().pharmacy_enabled,
        "gemini_keys": KeyPool().status(),  # labels only (#1 …abcd), never the keys themselves
    }
    if get_settings().pharmacy_enabled:
        out["pharmacies_by_status"] = grouped(Pharmacy.status, Pharmacy)
        out["orders_by_status"] = grouped(Order.status, Order)
    return out


@router.get("/metrics")
def pilot_metrics(_: User = Depends(admin_only), db: Session = Depends(get_db)):
    """TZ 7.10.3: diagnosis->order conversion, acceptance time, delivery time, dispute share, average check."""
    diagnoses = db.scalar(select(func.count(Diagnosis.id)).where(Diagnosis.outcome == "confident")) or 0
    orders_from_dx = db.scalar(select(func.count(func.distinct(Order.diagnosis_id))).where(Order.diagnosis_id.is_not(None))) or 0
    orders = db.scalars(select(Order)).all()
    accept_min, deliver_h = [], []
    for o in orders:
        created = next((e.created_at for e in o.events if e.status == "created"), None)
        acc = next((e.created_at for e in o.events if e.status == O_ACCEPTED), None)
        dlv = next((e.created_at for e in o.events if e.status == O_DELIVERED), None)
        if created and acc:
            accept_min.append((acc - created).total_seconds() / 60)
        if acc and dlv:
            deliver_h.append((dlv - acc).total_seconds() / 3600)
    disputed = db.scalar(select(func.count(func.distinct(OrderEvent.order_id))).where(OrderEvent.status == O_DISPUTE)) or 0
    completed = [o for o in orders if o.status in ("paid_cash", O_RESOLVED, O_REFUNDED, O_DELIVERED)]
    return {
        "confident_diagnoses": diagnoses,
        "diagnoses_with_order": orders_from_dx,
        "diagnosis_to_order_conversion": round(orders_from_dx / diagnoses, 3) if diagnoses else None,
        "orders_total": len(orders),
        "avg_accept_minutes": round(sum(accept_min) / len(accept_min), 1) if accept_min else None,
        "avg_delivery_hours": round(sum(deliver_h) / len(deliver_h), 1) if deliver_h else None,
        "dispute_share": round(disputed / len(completed), 3) if completed else None,
        "avg_check_uzs": round(sum(o.subtotal_uzs + o.delivery_fee_uzs for o in completed) / len(completed))
        if completed else None,
    }


@router.get("/users")
def users(q: str | None = None, role: str | None = None, page: int = Query(1, ge=1),
          _: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(User)
    if role:
        stmt = stmt.where(User.role == role)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.email.ilike(like), User.phone.like(like), User.name.ilike(like)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(User.id.desc()).offset((page - 1) * 50).limit(50)).all()
    return {"total": total, "items": [user_out(u) | {"is_active": u.is_active} for u in rows]}


class UserAdminIn(BaseModel):
    role: str | None = None
    is_active: bool | None = None
    name: str | None = Field(default=None, max_length=120)


class UserCreateIn(BaseModel):
    email: str = Field(max_length=320)
    name: str | None = Field(default=None, max_length=120)
    role: str = ROLE_FARMER


def _check_can_manage(me: User, target_role: str | None, new_role: str | None) -> None:
    """Admins manage farmers, agronomists and pharmacy owners; only the super admin manages admins."""
    if me.role == ROLE_SUPERADMIN:
        return
    if target_role in ADMIN_ROLES or new_role in ADMIN_ROLES:
        raise api_error(403, "superadmin_required")


@router.post("/users", status_code=201)
def create_user(body: UserCreateIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Pre-create an account (e.g. an agronomist). The person logs in with an e-mail code and gives consent."""
    try:
        email = normalize_email(body.email)
    except EmailError:
        raise api_error(400, "invalid_email") from None
    if body.role not in ROLES:
        raise api_error(400, "invalid_role")
    _check_can_manage(me, None, body.role)
    if db.scalar(select(User).where(User.email == email)):
        raise api_error(409, "email_exists")
    u = User(email=email, name=(body.name or "").strip() or None, role=body.role)
    db.add(u)
    db.flush()
    audit(db, me, "user.create", "user", u.id, email=mask_email(email), role=body.role)
    db.commit()
    return user_out(u) | {"is_active": u.is_active}


@router.put("/users/{user_id}")
def update_user(user_id: int, body: UserAdminIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    u = db.get(User, user_id)
    if u is None:
        raise api_error(404, "not_found")
    if u.id == me.id and ((body.role is not None and body.role != me.role) or body.is_active is False):
        raise api_error(400, "cannot_demote_self")
    _check_can_manage(me, u.role, body.role)
    changes = {}
    if body.role is not None and body.role != u.role:
        if body.role not in ROLES:
            raise api_error(400, "invalid_role")
        changes["role"] = f"{u.role} -> {body.role}"
        u.role = body.role
    if body.is_active is not None and body.is_active != u.is_active:
        changes["is_active"] = body.is_active
        u.is_active = body.is_active
    if body.name is not None:
        u.name = body.name.strip() or None
    if changes:
        audit(db, me, "user.update", "user", u.id, **changes)
    db.commit()
    return user_out(u) | {"is_active": u.is_active}


# ---------------------------------------------------------------- analytics (dashboard charts)
@router.get("/analytics")
def analytics(days: int = Query(30, ge=7, le=180), _: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Daily series + breakdowns for the dashboard. Grouping is done in Python (pilot scale, DB-agnostic)."""
    now = utcnow()
    start = (now - timedelta(days=days - 1)).date()
    start_dt = datetime.combine(start, datetime.min.time()).replace(tzinfo=now.tzinfo)
    dates = [(start + timedelta(days=i)).isoformat() for i in range(days)]

    def day(dt) -> str:
        return dt.date().isoformat()

    dx_rows = db.execute(
        select(Diagnosis.created_at, Diagnosis.outcome, Diagnosis.disease_id, Diagnosis.district, Diagnosis.engine,
               Diagnosis.latency_ms, Diagnosis.cache_hit, Diagnosis.source)
        .where(Diagnosis.created_at >= start_dt)
    ).all()
    dx_rows = [r for r in dx_rows if r.source != "demo"]  # synthetic map statistics are not real usage
    per_day = {d: {"date": d, "total": 0, "confident": 0} for d in dates}
    outcomes, diseases, districts, engines = Counter(), Counter(), Counter(), Counter()
    latencies, cache_hits = [], 0
    for r in dx_rows:
        k = day(r.created_at)
        if k in per_day:
            per_day[k]["total"] += 1
            per_day[k]["confident"] += int(r.outcome == "confident")
        outcomes[r.outcome or "pending"] += 1
        engines[r.engine or "-"] += 1
        if r.outcome == "confident" and r.disease_id:
            diseases[r.disease_id] += 1
        if r.district:
            districts[r.district] += 1
        if r.latency_ms and not r.cache_hit:
            latencies.append(r.latency_ms)
        cache_hits += int(bool(r.cache_hit))
    disease_rows = (
        {d.id: d for d in db.scalars(select(Disease).where(Disease.id.in_(list(diseases)))).all()} if diseases else {}
    )
    top_diseases = [
        {"disease_id": did, "slug": disease_rows[did].slug, "name_uz": disease_rows[did].name_uz,
         "name_ru": disease_rows[did].name_ru, "count": n}
        for did, n in diseases.most_common(12) if did in disease_rows and not disease_rows[did].is_healthy
    ][:10]

    users_per_day = {d: 0 for d in dates}
    for (created,) in db.execute(select(User.created_at).where(User.created_at >= start_dt)).all():
        if day(created) in users_per_day:
            users_per_day[day(created)] += 1

    orders_per_day = {d: {"date": d, "orders": 0, "revenue_uzs": 0} for d in dates}
    if get_settings().pharmacy_enabled:
        for o in db.scalars(select(Order).where(Order.created_at >= start_dt)).all():
            k = day(o.created_at)
            if k in orders_per_day:
                orders_per_day[k]["orders"] += 1
                if o.status in ("paid_cash", O_RESOLVED):
                    orders_per_day[k]["revenue_uzs"] += o.subtotal_uzs + o.delivery_fee_uzs

    total = len(dx_rows)
    return {
        "days": days,
        "totals": {
            "diagnoses": total,
            "confident_share": round(outcomes.get("confident", 0) / total, 3) if total else None,
            "new_users": sum(users_per_day.values()),
            "users_total": db.scalar(select(func.count(User.id))),
            "needs_review": db.scalar(select(func.count(Diagnosis.id)).where(Diagnosis.needs_review.is_(True))),
            "avg_latency_ms": round(sum(latencies) / len(latencies)) if latencies else None,
            "cache_hit_share": round(cache_hits / total, 3) if total else None,
        },
        "diagnoses_per_day": list(per_day.values()),
        "users_per_day": [{"date": d, "count": n} for d, n in users_per_day.items()],
        "orders_per_day": list(orders_per_day.values()),
        "outcomes": dict(outcomes),
        "engines": dict(engines),
        "top_diseases": top_diseases,
        "districts": [{"district": d, "count": n} for d, n in districts.most_common(12)],
    }
