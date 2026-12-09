"""M3 encyclopedia (public). Only `published` entries and only `approved` treatments are visible."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.text import normalize_search
from app.db import get_db
from app.deps import api_error, get_optional_user
from app.models import Crop, Disease, User
from app.models.catalog import STATUS_PUBLISHED
from app.serializers import crop_out, disease_out, treatment_out
from app.services.catalog import WARNING_KEY, WARNING_TEXT_UZ, visible_treatments

router = APIRouter(prefix="/api", tags=["encyclopedia"])


def _match(q: str | None, search_text: str) -> bool:
    nq = normalize_search(q)
    return not nq or nq in search_text


@router.get("/crops")
def list_crops(q: str | None = Query(None, max_length=80), db: Session = Depends(get_db)):
    crops = db.scalars(select(Crop).where(Crop.status == STATUS_PUBLISHED).order_by(Crop.name_uz)).all()
    counts: dict[int, int] = {}
    for d in db.scalars(select(Disease).where(Disease.status == STATUS_PUBLISHED, Disease.is_healthy.is_(False))):
        counts[d.crop_id] = counts.get(d.crop_id, 0) + 1
    return [crop_out(c) | {"disease_count": counts.get(c.id, 0)} for c in crops if _match(q, c.search_text)]


@router.get("/crops/{slug}")
def crop_detail(slug: str, db: Session = Depends(get_db)):
    c = db.scalar(select(Crop).where(Crop.slug == slug, Crop.status == STATUS_PUBLISHED))
    if c is None:
        raise api_error(404, "not_found")
    diseases = [d for d in c.diseases if d.status == STATUS_PUBLISHED]
    return crop_out(c, full=True) | {"diseases": [disease_out(d) for d in diseases]}


@router.get("/diseases")
def list_diseases(
    q: str | None = Query(None, max_length=80),
    crop: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = select(Disease, Crop).join(Crop).where(Disease.status == STATUS_PUBLISHED, Crop.status == STATUS_PUBLISHED)
    if crop:
        stmt = stmt.where(Crop.slug == crop)
    rows = db.execute(stmt.order_by(Crop.name_uz, Disease.name_uz)).all()
    return [disease_out(d, crop=c) for d, c in rows if _match(q, d.search_text + " " + c.search_text)]


@router.get("/diseases/{slug}")
def disease_detail(slug: str, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    d = db.scalar(select(Disease).where(Disease.slug == slug, Disease.status == STATUS_PUBLISHED))
    if d is None:
        raise api_error(404, "not_found")
    similar = db.scalars(
        select(Disease).where(Disease.slug.in_(d.similar or []), Disease.status == STATUS_PUBLISHED)
    ).all()
    ts = [] if d.is_healthy else visible_treatments(db, d.id, user.farm_type if user else None)
    return disease_out(d, full=True, crop=d.crop) | {
        "similar_diseases": [disease_out(x) for x in similar],
        "treatments": [treatment_out(t) for t in ts],
        "treatment_state": None if d.is_healthy else ("ready" if ts else "not_prepared"),
        "warning": {"key": WARNING_KEY, "text_uz": WARNING_TEXT_UZ},
    }


@router.get("/search")
def search(q: str = Query(..., min_length=1, max_length=80), db: Session = Depends(get_db)):
    """Latin and Cyrillic: 'bug'doy', 'bugʻdoy', 'буғдой', 'пшеница' all work (TZ M3)."""
    crops = [crop_out(c) for c in db.scalars(select(Crop).where(Crop.status == STATUS_PUBLISHED)) if _match(q, c.search_text)]
    rows = db.execute(
        select(Disease, Crop).join(Crop).where(Disease.status == STATUS_PUBLISHED, Crop.status == STATUS_PUBLISHED)
    ).all()
    diseases = [disease_out(d, crop=c) for d, c in rows if not d.is_healthy and _match(q, d.search_text)]
    return {"crops": crops, "diseases": diseases[:50]}
