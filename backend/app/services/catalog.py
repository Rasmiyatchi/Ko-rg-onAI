"""Encyclopedia + treatment visibility rules (TZ M3, M4, section 10)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.text import build_search_text
from app.models import Crop, Disease, Treatment
from app.models.catalog import METHOD_CHEMICAL, TREATMENT_APPROVED

WARNING_KEY = "treatment_warning"
WARNING_TEXT_UZ = "Dorini ishlatishdan oldin yorliqni o'qing va agronomga murojaat qiling."


def refresh_search_text(obj: Crop | Disease) -> None:
    if isinstance(obj, Crop):
        obj.search_text = build_search_text(obj.name_uz, obj.name_ru, obj.name_en, obj.slug)
    else:
        obj.search_text = build_search_text(obj.name_uz, obj.name_ru, obj.name_en, obj.scientific_name, obj.slug)


def is_treatment_visible(t: Treatment, farm_type: str | None = None) -> bool:
    """The single gate every farmer-facing treatment goes through."""
    if t.status != TREATMENT_APPROVED:  # rule 10.3
        return False
    if t.method == METHOD_CHEMICAL and not (t.registry_no or "").strip():  # rule 10.5
        return False
    if farm_type and t.applicable_to not in ("both", farm_type):  # TZ 8: household vs farm
        return False
    return True


def visible_treatments(db: Session, disease_id: int, farm_type: str | None = None) -> list[Treatment]:
    rows = db.scalars(
        select(Treatment).where(Treatment.disease_id == disease_id).order_by(Treatment.sort_order, Treatment.id)
    ).all()
    return [t for t in rows if is_treatment_visible(t, farm_type)]


def validate_for_approval(t: Treatment) -> str | None:
    """Return an error code if the treatment cannot be approved."""
    if not (t.title_uz or "").strip():
        return "title_required"
    if t.method == METHOD_CHEMICAL:
        if not (t.product_name or "").strip():
            return "product_name_required"
        if not (t.registry_no or "").strip():
            return "registry_no_required"
        if not (t.dosage or "").strip():
            return "dosage_required"
    return None
