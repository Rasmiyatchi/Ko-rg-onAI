"""Seeding. Idempotent: existing rows (possibly edited by the agronomist) are never overwritten.

    python -m app.seed                      core taxonomy (+ dev users in ENV=dev, + demo data if SEED_DEMO=true)
    python -m app.seed create-admin EMAIL   create/promote an admin (use this in prod)
"""

from __future__ import annotations

import logging
import random
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.text import normalize_email
from app.db import utcnow
from app.models import (
    Consent,
    Crop,
    DeliveryZone,
    Diagnosis,
    Disease,
    Pharmacy,
    PharmacyRequiredDoc,
    PharmacyStock,
    Product,
    ProductAnalog,
    Treatment,
    TreatmentProduct,
    User,
)
from app.models.catalog import STATUS_PUBLISHED, TREATMENT_APPROVED
from app.models.user import (
    ALL_CONSENTS,
    ROLE_ADMIN,
    ROLE_AGRONOMIST,
    ROLE_FARMER,
    ROLE_PHARMACY_OWNER,
    ROLE_SUPERADMIN,
)
from app.seed.data import CROPS, DISEASES, MEASURES
from app.services.catalog import refresh_search_text

log = logging.getLogger("korgon.seed")

DEV_USERS = [
    ("superadmin@korgon.test", "+998900000000", "Super admin (dev)", ROLE_SUPERADMIN),
    ("admin@korgon.test", "+998900000001", "Admin (dev)", ROLE_ADMIN),
    ("agronom@korgon.test", "+998900000002", "Agronom (dev)", ROLE_AGRONOMIST),
    ("dorixona@korgon.test", "+998900000003", "Dorixona egasi (dev)", ROLE_PHARMACY_OWNER),
    ("fermer@korgon.test", "+998900000004", "Fermer (dev)", ROLE_FARMER),
]
DEMO_ACCOUNTS = [  # created by seed_demo
    ("dorixona2@korgon.test", "+998900000005"),
    ("arizachi@korgon.test", "+998900000006"),
    ("demo-stats@korgon.test", "+998900000007"),
]


def seed_core(db: Session) -> None:
    crops = {c.slug: c for c in db.scalars(select(Crop)).all()}
    for c in CROPS:
        if c["slug"] not in crops:
            crop = Crop(**c)
            refresh_search_text(crop)
            db.add(crop)
            crops[c["slug"]] = crop
    db.flush()
    existing = set(db.scalars(select(Disease.slug)).all())
    for d in DISEASES:
        if d["slug"] in existing:
            continue
        kind = d.get("kind", "disease")
        disease = Disease(
            slug=d["slug"], crop_id=crops[d["crop"]].id, is_healthy=kind == "healthy", kind=kind,
            name_uz=d["name_uz"], name_ru=d.get("name_ru"), name_en=d.get("name_en"), scientific_name=d.get("sci"),
            symptoms_uz=d.get("symptoms"), causes_uz=d.get("causes"), season_uz=d.get("season"),
            risk_level=d.get("risk", "medium"), similar=d.get("similar", []),
        )
        refresh_search_text(disease)
        db.add(disease)
        db.flush()
        for i, key in enumerate(d.get("measures", [])):
            title, text = MEASURES[key]
            db.add(Treatment(disease_id=disease.id, method="agrotechnical", title_uz=title, description_uz=text,
                             applicable_to="both", sort_order=i))
    if not db.scalar(select(PharmacyRequiredDoc).limit(1)):
        db.add_all([
            PharmacyRequiredDoc(code="license", title_uz="Faoliyat uchun litsenziya / ruxsatnoma (skan)",
                                title_ru="Лицензия / разрешение на деятельность (скан)", required=True),
            PharmacyRequiredDoc(code="stir_certificate", title_uz="STIR guvohnomasi",
                                title_ru="Свидетельство ИНН", required=False),
        ])
    db.commit()
    log.info("core seed done")


def _user(db: Session, email: str, phone: str | None, name: str, role: str, district: str | None = "qibray") -> User:
    u = db.scalar(select(User).where(User.email == email))
    if u is None and phone:  # databases created before e-mail login: attach the address to the old row
        u = db.scalar(select(User).where(User.phone == phone, User.email.is_(None)))
        if u is not None:
            u.email = email
    if u is None:
        u = User(email=email, phone=phone, name=name, role=role, region="toshkent_vil", district=district,
                 crops=["tomato", "potato", "grape"])
        u.consents = [Consent(kind=k, version=get_settings().consent_version) for k in ALL_CONSENTS]
        db.add(u)
        db.flush()
    return u


def seed_dev_users(db: Session) -> None:
    if get_settings().env == "prod":
        return
    for email, phone, name, role in DEV_USERS:
        _user(db, email, phone, name, role)
    # demo accounts created before e-mail login (SEED_DEMO databases): give them their e-mail too
    for email, phone in DEMO_ACCOUNTS:
        u = db.scalar(select(User).where(User.phone == phone, User.email.is_(None)))
        if u is not None and db.scalar(select(User).where(User.email == email)) is None:
            u.email = email
    db.commit()
    log.info("dev users: %s", ", ".join(e for e, _, _, _ in DEV_USERS))


def _publish_untouched_content(db: Session, agro: User) -> None:
    """Demo: publish seeded content nobody has reviewed yet (runs on every start, so newly added crops appear).
    Items an agronomist has already touched (published/unpublished/approved/rejected) are left as they are."""
    now = utcnow()
    for c in db.scalars(select(Crop).where(Crop.status != STATUS_PUBLISHED, Crop.updated_by.is_(None))):
        c.status = STATUS_PUBLISHED
    for d in db.scalars(select(Disease).where(Disease.status != STATUS_PUBLISHED, Disease.reviewed_by.is_(None))):
        d.status, d.reviewed_by, d.published_at = STATUS_PUBLISHED, agro.id, now
    for t in db.scalars(select(Treatment).where(Treatment.method == "agrotechnical", Treatment.status == "draft",
                                                Treatment.approved_by.is_(None))):
        t.status, t.approved_by, t.approved_at = TREATMENT_APPROVED, agro.id, now
    db.flush()


def seed_demo(db: Session) -> None:
    """Local demo only: publishes the draft taxonomy, approves agrotechnical measures, adds clearly
    fake DEMO products/pharmacies and synthetic map statistics. Never enable in prod."""
    if get_settings().env == "prod":
        raise RuntimeError("demo seed is not allowed in prod")
    agro = _user(db, "agronom@korgon.test", "+998900000002", "Agronom (dev)", ROLE_AGRONOMIST)
    _publish_untouched_content(db, agro)
    if db.scalar(select(Product).where(Product.registry_no == "DEMO-001")):
        db.commit()
        return
    now = utcnow()

    products = [
        Product(name="DEMO Fungitsid A (namuna)", registry_no="DEMO-001", active_substance="DEMO modda X",
                manufacturer="DEMO", pack_size="1 kg", category="fungicide"),
        Product(name="DEMO Fungitsid B (analog, namuna)", registry_no="DEMO-002", active_substance="DEMO modda X",
                manufacturer="DEMO", pack_size="500 g", category="fungicide"),
        Product(name="DEMO Insektitsid C (namuna)", registry_no="DEMO-003", active_substance="DEMO modda Y",
                manufacturer="DEMO", pack_size="250 ml", category="insecticide"),
    ]
    db.add_all(products)
    db.flush()
    db.add(ProductAnalog(product_id=products[0].id, analog_product_id=products[1].id, approved_by=agro.id,
                         approved_at=now))
    demo_dose = "DEMO: bu haqiqiy doza emas. Agronom yorliqdagi dozani kiritadi."
    for slug, product in [("tomato-late-blight", products[0]), ("potato-late-blight", products[0]),
                          ("grape-powdery-mildew", products[0]), ("apple-scab", products[0]),
                          ("tomato-spider-mite", products[2])]:
        d = db.scalar(select(Disease).where(Disease.slug == slug))
        t = Treatment(disease_id=d.id, method="chemical", title_uz=f"Kimyoviy himoya — {product.name}",
                      product_name=product.name, active_substance=product.active_substance,
                      registry_no=product.registry_no, dosage=demo_dose,
                      application="DEMO: qo'llash tartibi yorliqdan kiritiladi.",
                      precautions="Himoya kiyimi, qo'lqop va niqobdan foydalaning. Bolalardan uzoqda saqlang.",
                      applicable_to="both", sort_order=50, status=TREATMENT_APPROVED, approved_by=agro.id,
                      approved_at=now)
        db.add(t)
        db.flush()
        db.add(TreatmentProduct(treatment_id=t.id, product_id=product.id))

    owner1 = _user(db, "dorixona@korgon.test", "+998900000003", "Dorixona egasi (dev)", ROLE_PHARMACY_OWNER)
    owner2 = _user(db, "dorixona2@korgon.test", "+998900000005", "Dorixona egasi 2 (dev)", ROLE_PHARMACY_OWNER, "zangiota")
    owner3 = _user(db, "arizachi@korgon.test", "+998900000006", "Arizachi (dev)", ROLE_FARMER, "parkent")
    valid = date.today() + timedelta(days=365)
    ph1 = Pharmacy(owner_user_id=owner1.id, name="DEMO Agro Dorixona Qibray", stir="123456789",
                   address="Qibray tumani, DEMO ko'chasi 1", district="qibray", phone="+998900000003",
                   work_hours="08:00–19:00", license_no="DEMO-LIC-1", license_valid_until=valid, status="verified",
                   delivery_mode="self", lat=41.39, lng=69.47, verified_by=agro.id, verified_at=now)
    ph2 = Pharmacy(owner_user_id=owner2.id, name="DEMO Zangiota Agro", stir="987654321",
                   address="Zangiota tumani, DEMO ko'chasi 5", district="zangiota", phone="+998900000005",
                   work_hours="09:00–18:00", license_no="DEMO-LIC-2", license_valid_until=valid, status="verified",
                   delivery_mode="self", lat=41.22, lng=69.15, verified_by=agro.id, verified_at=now)
    ph3 = Pharmacy(owner_user_id=owner3.id, name="DEMO Tasdiqlanmagan dorixona", stir="111222333",
                   address="Parkent tumani", district="parkent", phone="+998900000006", work_hours="09:00–18:00",
                   license_no="DEMO-LIC-3", license_valid_until=valid, status="pending", delivery_mode="pickup")
    db.add_all([ph1, ph2, ph3])
    db.flush()
    for ph, prices in [(ph1, [95_000, 70_000, 48_000]), (ph2, [92_000, 0, 52_000]), (ph3, [80_000, 0, 0])]:
        for product, price in zip(products, prices, strict=True):
            if price:
                db.add(PharmacyStock(pharmacy_id=ph.id, product_id=product.id, price_uzs=price, qty=25))
    for district_id, fee in [("qibray", 0), ("toshkent_t", 15_000), ("yuqorichirchiq", 20_000), ("parkent", 25_000)]:
        db.add(DeliveryZone(pharmacy_id=ph1.id, district=district_id, fee_uzs=fee, min_order_uzs=50_000, eta_hours=24))
    for district_id, fee in [("zangiota", 0), ("yangiyol", 15_000), ("qibray", 20_000), ("chinoz", 25_000)]:
        db.add(DeliveryZone(pharmacy_id=ph2.id, district=district_id, fee_uzs=fee, min_order_uzs=50_000, eta_hours=36))

    # synthetic map statistics, owned by a dedicated demo account so nobody's history is polluted
    stats_user = _user(db, "demo-stats@korgon.test", None, "Demo statistika", ROLE_FARMER)
    rnd = random.Random(42)
    diseases = [d for d in db.scalars(select(Disease).where(Disease.is_healthy.is_(False)))]
    hot = {"qibray": 3, "parkent": 2, "zangiota": 2, "bostonliq": 1.5, "chinoz": 1.2}
    districts = ["qibray", "parkent", "zangiota", "bostonliq", "chinoz", "yangiyol", "piskent", "ohangaron",
                 "toshkent_t", "yuqorichirchiq", "boka", "oqqorgon"]
    for _ in range(90):
        dist = rnd.choices(districts, weights=[hot.get(x, 0.5) for x in districts])[0]
        d = rnd.choice(diseases)
        db.add(Diagnosis(user_id=stats_user.id, status="done", outcome="confident", source="demo", region="toshkent_vil",
                         district=dist, engine="demo", engine_version="demo", disease_id=d.id, crop_id=d.crop_id,
                         confidence=round(rnd.uniform(0.7, 0.97), 3), created_at=now - timedelta(days=rnd.randint(0, 27)),
                         finished_at=now))
    db.commit()
    log.info("demo seed done (DEMO products, 3 pharmacies, synthetic map data)")


def create_admin(db: Session, email: str, role: str = ROLE_ADMIN) -> User:
    """CLI (run by the owner on the server): make the account with this e-mail an admin / super admin."""
    if role not in (ROLE_ADMIN, ROLE_SUPERADMIN):
        raise ValueError(role)
    e = normalize_email(email)
    u = db.scalar(select(User).where(User.email == e))
    if u is None:
        u = User(email=e, role=role)
        u.consents = [Consent(kind=k, version=get_settings().consent_version) for k in ALL_CONSENTS]
        db.add(u)
    u.role, u.is_active = role, True
    db.commit()
    return u
