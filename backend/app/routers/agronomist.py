"""M6 agronomist panel: review queue, feedback, encyclopedia editing/publishing, treatment approval,
product links and analog approval."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db import get_db, utcnow
from app.deps import api_error, require_roles
from app.models import (
    Crop,
    Diagnosis,
    DiagnosisFeedback,
    Disease,
    Product,
    ProductAnalog,
    Treatment,
    TreatmentProduct,
    User,
)
from app.models.catalog import (
    APPLICABLE_TO,
    STATUS_DRAFT,
    STATUS_PUBLISHED,
    TREATMENT_APPROVED,
    TREATMENT_DRAFT,
    TREATMENT_METHODS,
    TREATMENT_REJECTED,
)
from app.models.diagnosis import FEEDBACK_VERDICTS
from app.models.user import ROLE_ADMIN, ROLE_AGRONOMIST
from app.routers.diagnoses import diagnosis_full
from app.serializers import crop_out, diagnosis_brief, disease_out, iso, treatment_out
from app.services.audit import audit
from app.services.catalog import refresh_search_text, validate_for_approval

router = APIRouter(prefix="/api/agronomist", tags=["agronomist"])
staff = require_roles(ROLE_AGRONOMIST, ROLE_ADMIN)
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


# ---------------------------------------------------------------- review queue / feedback
@router.get("/stats")
def stats(_: User = Depends(staff), db: Session = Depends(get_db)):
    fb = db.execute(select(DiagnosisFeedback.verdict, func.count()).group_by(DiagnosisFeedback.verdict)).all()
    fb_counts = {v: c for v, c in fb}
    reviewed = sum(fb_counts.values())
    return {
        "diagnoses_total": db.scalar(select(func.count(Diagnosis.id))),
        "needs_review": db.scalar(select(func.count(Diagnosis.id)).where(Diagnosis.needs_review.is_(True))),
        "feedback": fb_counts,
        "agreement_rate": round(fb_counts.get("correct", 0) / reviewed, 3) if reviewed else None,
        "treatments_draft": db.scalar(select(func.count(Treatment.id)).where(Treatment.status == TREATMENT_DRAFT)),
        "diseases_draft": db.scalar(select(func.count(Disease.id)).where(Disease.status == STATUS_DRAFT)),
        "analogs_pending": db.scalar(select(func.count(ProductAnalog.id)).where(ProductAnalog.approved_by.is_(None))),
    }


@router.get("/diagnoses")
def diagnoses(
    needs_review: bool | None = None,
    outcome: str | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(30, ge=1, le=100),
    _: User = Depends(staff),
    db: Session = Depends(get_db),
):
    q = select(Diagnosis).where(Diagnosis.status == "done")
    if needs_review is not None:
        q = q.where(Diagnosis.needs_review.is_(needs_review))
    if outcome:
        q = q.where(Diagnosis.outcome == outcome)
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    rows = db.scalars(q.order_by(Diagnosis.id.desc()).offset((page - 1) * size).limit(size)).all()
    diseases = {d.id: d for d in db.scalars(select(Disease)).all()}
    crops = {c.id: c for c in db.scalars(select(Crop)).all()}
    return {
        "total": total,
        "items": [
            diagnosis_brief(d, diseases.get(d.disease_id), crops.get(d.crop_id)) | {"feedback_count": len(d.feedback)}
            for d in rows
        ],
    }


@router.get("/diagnoses/{diagnosis_id}")
def diagnosis_detail(diagnosis_id: int, user: User = Depends(staff), db: Session = Depends(get_db)):
    dx = db.get(Diagnosis, diagnosis_id)
    if dx is None:
        raise api_error(404, "not_found")
    return diagnosis_full(db, dx, user, staff_view=True)


class FeedbackIn(BaseModel):
    verdict: str
    correct_disease_id: int | None = None
    comment: str | None = Field(default=None, max_length=2000)


@router.post("/diagnoses/{diagnosis_id}/feedback")
def feedback(diagnosis_id: int, body: FeedbackIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    dx = db.get(Diagnosis, diagnosis_id)
    if dx is None:
        raise api_error(404, "not_found")
    if body.verdict not in FEEDBACK_VERDICTS:
        raise api_error(400, "invalid_verdict")
    if body.verdict == "other_disease":
        if not body.correct_disease_id or db.get(Disease, body.correct_disease_id) is None:
            raise api_error(400, "correct_disease_required")
    fb = DiagnosisFeedback(
        diagnosis_id=dx.id,
        agronomist_id=user.id,
        verdict=body.verdict,
        correct_disease_id=body.correct_disease_id if body.verdict == "other_disease" else None,
        comment=body.comment,
    )
    db.add(fb)
    dx.needs_review = False
    db.commit()
    return {"id": fb.id, "verdict": fb.verdict, "created_at": iso(fb.created_at)}


# ---------------------------------------------------------------- encyclopedia editing
class CropIn(BaseModel):
    slug: str | None = Field(default=None, max_length=64)
    name_uz: str | None = Field(default=None, max_length=120)
    name_ru: str | None = Field(default=None, max_length=120)
    name_en: str | None = Field(default=None, max_length=120)
    category: str | None = Field(default=None, max_length=32)
    description_uz: str | None = None
    description_ru: str | None = None
    image_url: str | None = Field(default=None, max_length=500)


class DiseaseIn(BaseModel):
    slug: str | None = Field(default=None, max_length=80)
    crop_id: int | None = None
    is_healthy: bool | None = None
    kind: str | None = None
    name_uz: str | None = Field(default=None, max_length=160)
    name_ru: str | None = Field(default=None, max_length=160)
    name_en: str | None = Field(default=None, max_length=160)
    scientific_name: str | None = Field(default=None, max_length=160)
    symptoms_uz: str | None = None
    symptoms_ru: str | None = None
    causes_uz: str | None = None
    causes_ru: str | None = None
    season_uz: str | None = Field(default=None, max_length=255)
    season_ru: str | None = Field(default=None, max_length=255)
    risk_level: str | None = None
    similar: list[str] | None = None
    images: list[dict] | None = None


class PublishIn(BaseModel):
    published: bool


def _apply(obj, body: BaseModel) -> None:
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)


def _check_slug(slug: str | None) -> None:
    if slug is not None and not SLUG_RE.match(slug):
        raise api_error(400, "invalid_slug")


@router.get("/crops")
def all_crops(_: User = Depends(staff), db: Session = Depends(get_db)):
    crops = db.scalars(select(Crop).order_by(Crop.name_uz)).all()
    return [crop_out(c, full=True) | {"diseases": [disease_out(d) for d in c.diseases]} for c in crops]


@router.post("/crops")
def create_crop(body: CropIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    if not body.slug or not body.name_uz:
        raise api_error(400, "slug_and_name_required")
    _check_slug(body.slug)
    if db.scalar(select(Crop).where(Crop.slug == body.slug)):
        raise api_error(409, "slug_exists")
    c = Crop(updated_by=user.id)
    _apply(c, body)
    refresh_search_text(c)
    db.add(c)
    db.commit()
    return crop_out(c, full=True)


@router.put("/crops/{crop_id}")
def update_crop(crop_id: int, body: CropIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    c = db.get(Crop, crop_id)
    if c is None:
        raise api_error(404, "not_found")
    _check_slug(body.slug)
    _apply(c, body)
    c.updated_by = user.id
    refresh_search_text(c)
    db.commit()
    return crop_out(c, full=True)


@router.post("/crops/{crop_id}/publish")
def publish_crop(crop_id: int, body: PublishIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    c = db.get(Crop, crop_id)
    if c is None:
        raise api_error(404, "not_found")
    c.status = STATUS_PUBLISHED if body.published else STATUS_DRAFT
    c.updated_by = user.id
    audit(db, user, "crop.publish" if body.published else "crop.unpublish", "crop", c.id, slug=c.slug)
    db.commit()
    return crop_out(c, full=True)


@router.get("/diseases/{disease_id}")
def get_disease(disease_id: int, _: User = Depends(staff), db: Session = Depends(get_db)):
    d = db.get(Disease, disease_id)
    if d is None:
        raise api_error(404, "not_found")
    links = db.execute(select(TreatmentProduct)).scalars().all()
    by_t: dict[int, list[int]] = {}
    for link in links:
        by_t.setdefault(link.treatment_id, []).append(link.product_id)
    return disease_out(d, full=True, crop=d.crop) | {
        "treatments": [treatment_out(t, admin=True) | {"product_ids": by_t.get(t.id, [])} for t in d.treatments]
    }


@router.post("/diseases")
def create_disease(body: DiseaseIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    if not body.slug or not body.name_uz or not body.crop_id:
        raise api_error(400, "slug_name_crop_required")
    _check_slug(body.slug)
    if db.get(Crop, body.crop_id) is None:
        raise api_error(400, "invalid_crop")
    if db.scalar(select(Disease).where(Disease.slug == body.slug)):
        raise api_error(409, "slug_exists")
    d = Disease()
    _apply(d, body)
    refresh_search_text(d)
    db.add(d)
    db.commit()
    return disease_out(d, full=True)


@router.put("/diseases/{disease_id}")
def update_disease(disease_id: int, body: DiseaseIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    d = db.get(Disease, disease_id)
    if d is None:
        raise api_error(404, "not_found")
    _check_slug(body.slug)
    if body.risk_level is not None and body.risk_level not in ("low", "medium", "high"):
        raise api_error(400, "invalid_risk_level")
    _apply(d, body)
    refresh_search_text(d)
    db.commit()
    return disease_out(d, full=True)


@router.post("/diseases/{disease_id}/publish")
def publish_disease(disease_id: int, body: PublishIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    d = db.get(Disease, disease_id)
    if d is None:
        raise api_error(404, "not_found")
    if body.published:
        if not d.is_healthy and not (d.symptoms_uz or "").strip():
            raise api_error(400, "symptoms_required")
        d.status, d.reviewed_by, d.published_at = STATUS_PUBLISHED, user.id, utcnow()
    else:
        d.status = STATUS_DRAFT
    audit(db, user, "disease.publish" if body.published else "disease.unpublish", "disease", d.id, slug=d.slug)
    db.commit()
    return disease_out(d, full=True)


# ---------------------------------------------------------------- treatments (M4)
class TreatmentIn(BaseModel):
    disease_id: int | None = None
    method: str | None = None
    title_uz: str | None = Field(default=None, max_length=200)
    title_ru: str | None = Field(default=None, max_length=200)
    description_uz: str | None = None
    description_ru: str | None = None
    product_name: str | None = Field(default=None, max_length=160)
    active_substance: str | None = Field(default=None, max_length=160)
    registry_no: str | None = Field(default=None, max_length=64)
    dosage: str | None = None
    application: str | None = None
    precautions: str | None = None
    applicable_to: str | None = None
    sort_order: int | None = None


def _validate_treatment_fields(body: TreatmentIn) -> None:
    if body.method is not None and body.method not in TREATMENT_METHODS:
        raise api_error(400, "invalid_method")
    if body.applicable_to is not None and body.applicable_to not in APPLICABLE_TO:
        raise api_error(400, "invalid_applicable_to")


@router.post("/treatments")
def create_treatment(body: TreatmentIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    _validate_treatment_fields(body)
    if not body.disease_id or db.get(Disease, body.disease_id) is None:
        raise api_error(400, "invalid_disease")
    if not body.method or not body.title_uz:
        raise api_error(400, "method_and_title_required")
    t = Treatment(created_by=user.id, status=TREATMENT_DRAFT)
    _apply(t, body)
    db.add(t)
    db.commit()
    return treatment_out(t, admin=True)


@router.put("/treatments/{treatment_id}")
def update_treatment(treatment_id: int, body: TreatmentIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    t = db.get(Treatment, treatment_id)
    if t is None:
        raise api_error(404, "not_found")
    _validate_treatment_fields(body)
    _apply(t, body)
    # Any edit of an approved record sends it back to draft: farmers never see unreviewed text.
    if t.status == TREATMENT_APPROVED:
        t.status, t.approved_by, t.approved_at = TREATMENT_DRAFT, None, None
    db.commit()
    return treatment_out(t, admin=True)


@router.post("/treatments/{treatment_id}/approve")
def approve_treatment(treatment_id: int, user: User = Depends(staff), db: Session = Depends(get_db)):
    t = db.get(Treatment, treatment_id)
    if t is None:
        raise api_error(404, "not_found")
    err = validate_for_approval(t)
    if err:
        raise api_error(400, err)
    t.status, t.approved_by, t.approved_at = TREATMENT_APPROVED, user.id, utcnow()
    audit(db, user, "treatment.approve", "treatment", t.id, method=t.method, registry_no=t.registry_no)
    db.commit()
    return treatment_out(t, admin=True)


@router.post("/treatments/{treatment_id}/reject")
def reject_treatment(treatment_id: int, user: User = Depends(staff), db: Session = Depends(get_db)):
    t = db.get(Treatment, treatment_id)
    if t is None:
        raise api_error(404, "not_found")
    t.status, t.approved_by, t.approved_at = TREATMENT_REJECTED, None, None
    audit(db, user, "treatment.reject", "treatment", t.id)
    db.commit()
    return treatment_out(t, admin=True)


@router.delete("/treatments/{treatment_id}")
def delete_treatment(treatment_id: int, user: User = Depends(staff), db: Session = Depends(get_db)):
    t = db.get(Treatment, treatment_id)
    if t is None:
        raise api_error(404, "not_found")
    db.execute(delete(TreatmentProduct).where(TreatmentProduct.treatment_id == t.id))
    db.delete(t)
    audit(db, user, "treatment.delete", "treatment", t.id, title=t.title_uz)
    db.commit()
    return {"deleted": True}


class ProductLinksIn(BaseModel):
    product_ids: list[int]


@router.put("/treatments/{treatment_id}/products")
def set_treatment_products(
    treatment_id: int, body: ProductLinksIn, user: User = Depends(staff), db: Session = Depends(get_db)
):
    t = db.get(Treatment, treatment_id)
    if t is None:
        raise api_error(404, "not_found")
    ids = set(body.product_ids)
    found = set(db.scalars(select(Product.id).where(Product.id.in_(ids))).all()) if ids else set()
    if found != ids:
        raise api_error(400, "unknown_product")
    db.execute(delete(TreatmentProduct).where(TreatmentProduct.treatment_id == t.id))
    for pid in ids:
        db.add(TreatmentProduct(treatment_id=t.id, product_id=pid))
    db.commit()
    return {"treatment_id": t.id, "product_ids": sorted(ids)}


# ---------------------------------------------------------------- products / analogs (MVP-2 data)
@router.get("/products")
def products(_: User = Depends(staff), db: Session = Depends(get_db)):
    return [
        {"id": p.id, "name": p.name, "registry_no": p.registry_no, "active_substance": p.active_substance,
         "category": p.category, "manufacturer": p.manufacturer, "pack_size": p.pack_size}
        for p in db.scalars(select(Product).order_by(Product.name)).all()
    ]


class AnalogIn(BaseModel):
    product_id: int
    analog_product_id: int


def _analog_out(a: ProductAnalog, names: dict[int, Product]) -> dict:
    p, q = names.get(a.product_id), names.get(a.analog_product_id)
    return {
        "id": a.id,
        "product": {"id": p.id, "name": p.name, "active_substance": p.active_substance} if p else None,
        "analog": {"id": q.id, "name": q.name, "active_substance": q.active_substance} if q else None,
        "approved": a.approved_by is not None,
        "approved_at": iso(a.approved_at),
    }


@router.get("/analogs")
def analogs(_: User = Depends(staff), db: Session = Depends(get_db)):
    names = {p.id: p for p in db.scalars(select(Product)).all()}
    return [_analog_out(a, names) for a in db.scalars(select(ProductAnalog).order_by(ProductAnalog.id.desc())).all()]


@router.post("/analogs")
def add_analog(body: AnalogIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    if body.product_id == body.analog_product_id:
        raise api_error(400, "same_product")
    p, q = db.get(Product, body.product_id), db.get(Product, body.analog_product_id)
    if p is None or q is None:
        raise api_error(400, "unknown_product")
    a = db.scalar(
        select(ProductAnalog).where(
            ProductAnalog.product_id == p.id, ProductAnalog.analog_product_id == q.id
        )
    ) or ProductAnalog(product_id=p.id, analog_product_id=q.id)
    a.approved_by, a.approved_at = user.id, utcnow()
    db.add(a)
    db.flush()
    audit(db, user, "analog.approve", "product", p.id, analog_id=q.id)
    db.commit()
    return _analog_out(a, {p.id: p, q.id: q})


@router.post("/analogs/{analog_id}/approve")
def approve_analog(analog_id: int, user: User = Depends(staff), db: Session = Depends(get_db)):
    a = db.get(ProductAnalog, analog_id)
    if a is None:
        raise api_error(404, "not_found")
    a.approved_by, a.approved_at = user.id, utcnow()
    db.commit()
    names = {p.id: p for p in db.scalars(select(Product).where(Product.id.in_([a.product_id, a.analog_product_id])))}
    return _analog_out(a, names)


@router.delete("/analogs/{analog_id}")
def delete_analog(analog_id: int, user: User = Depends(staff), db: Session = Depends(get_db)):
    a = db.get(ProductAnalog, analog_id)
    if a is None:
        raise api_error(404, "not_found")
    db.delete(a)
    audit(db, user, "analog.delete", "product", a.product_id, analog_id=a.analog_product_id)
    db.commit()
    return {"deleted": True}
