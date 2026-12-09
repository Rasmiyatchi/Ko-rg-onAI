"""Plain-dict serializers (kept explicit so nothing internal leaks into API responses)."""

from __future__ import annotations

from app.models import Consent, Crop, Diagnosis, Disease, Treatment, User


def iso(dt) -> str | None:
    return dt.isoformat() if dt else None


def user_out(u: User, consents: list[Consent] | None = None) -> dict:
    d = {
        "id": u.id,
        "email": u.email,
        "phone": u.phone,
        "name": u.name,
        "role": u.role,
        "region": u.region,
        "district": u.district,
        "crops": u.crops or [],
        "farm_type": u.farm_type,
        "language": u.language,
        "created_at": iso(u.created_at),
        "profile_complete": bool(u.name and u.region),
    }
    if consents is not None:
        d["consents"] = [{"kind": c.kind, "version": c.version, "accepted_at": iso(c.accepted_at)} for c in consents]
    return d


def crop_out(c: Crop, full: bool = False) -> dict:
    d = {
        "id": c.id,
        "slug": c.slug,
        "name_uz": c.name_uz,
        "name_ru": c.name_ru,
        "name_en": c.name_en,
        "category": c.category,
        "image_url": c.image_url,
        "status": c.status,
    }
    if full:
        d.update(description_uz=c.description_uz, description_ru=c.description_ru)
    return d


def disease_out(d: Disease, full: bool = False, crop: Crop | None = None) -> dict:
    out = {
        "id": d.id,
        "slug": d.slug,
        "crop_id": d.crop_id,
        "is_healthy": d.is_healthy,
        "kind": d.kind,
        "name_uz": d.name_uz,
        "name_ru": d.name_ru,
        "name_en": d.name_en,
        "scientific_name": d.scientific_name,
        "risk_level": d.risk_level,
        "status": d.status,
    }
    if crop is not None:
        out["crop"] = crop_out(crop)
    if full:
        out.update(
            symptoms_uz=d.symptoms_uz,
            symptoms_ru=d.symptoms_ru,
            causes_uz=d.causes_uz,
            causes_ru=d.causes_ru,
            season_uz=d.season_uz,
            season_ru=d.season_ru,
            similar=d.similar or [],
            images=d.images or [],
        )
    return out


def treatment_out(t: Treatment, admin: bool = False) -> dict:
    d = {
        "id": t.id,
        "disease_id": t.disease_id,
        "method": t.method,
        "title_uz": t.title_uz,
        "title_ru": t.title_ru,
        "description_uz": t.description_uz,
        "description_ru": t.description_ru,
        "product_name": t.product_name,
        "active_substance": t.active_substance,
        "registry_no": t.registry_no,
        "dosage": t.dosage,
        "application": t.application,
        "precautions": t.precautions,
        "applicable_to": t.applicable_to,
    }
    if admin:
        d.update(
            status=t.status,
            sort_order=t.sort_order,
            approved_by=t.approved_by,
            approved_at=iso(t.approved_at),
            updated_at=iso(t.updated_at),
        )
    return d


def diagnosis_brief(dx: Diagnosis, disease: Disease | None = None, crop: Crop | None = None) -> dict:
    return {
        "id": dx.id,
        "status": dx.status,
        "outcome": dx.outcome,
        "confidence": dx.confidence,
        "needs_review": dx.needs_review,
        "engine": dx.engine,
        "created_at": iso(dx.created_at),
        "district": dx.district,
        "crop_hint": dx.crop_hint,
        "image_ids": [i.id for i in dx.images],
        "disease": disease_out(disease) if disease else None,
        "crop": crop_out(crop) if crop else None,
        "error_code": dx.error_code,
        "source": dx.source,
    }
