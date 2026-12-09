"""Seed catalogue (55 crops, ~250 labels): integrity of the data the closed diagnosis list is built from."""

import re
from collections import Counter

from sqlalchemy import func, select

from app.config import get_settings
from app.engines.base import Label
from app.engines.gemini import GeminiEngine
from app.models import Crop, Disease
from app.seed.data import CROPS, DISEASES, MEASURES

CATEGORIES = {"vegetable", "melon", "herb", "legume", "forage", "grain", "technical", "fruit", "nut", "berry"}
KINDS = {"disease", "healthy", "virus", "pest", "parasite", "disorder"}


def test_catalogue_is_consistent():
    crop_slugs = [c["slug"] for c in CROPS]
    assert len(crop_slugs) >= 50 and len(set(crop_slugs)) == len(crop_slugs)
    disease_slugs = [d["slug"] for d in DISEASES]
    dupes = [s for s, n in Counter(disease_slugs).items() if n > 1]
    assert not dupes, dupes
    known = set(disease_slugs)
    slug_re = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
    for c in CROPS:
        assert slug_re.match(c["slug"]) and c["name_uz"] and c["name_ru"] and c["name_en"], c["slug"]
        assert c["category"] in CATEGORIES, c["slug"]
    healthy = Counter(d["crop"] for d in DISEASES if d.get("kind") == "healthy")
    for c in crop_slugs:
        assert healthy[c] == 1, f"{c}: exactly one 'healthy' label expected"
    for d in DISEASES:
        slug = d["slug"]
        assert slug_re.match(slug) and d["crop"] in crop_slugs, slug
        assert d.get("kind", "disease") in KINDS, slug
        assert d["name_uz"] and d.get("name_ru"), slug
        assert d.get("risk", "medium") in ("low", "medium", "high"), slug
        for m in d.get("measures", []):
            assert m in MEASURES, (slug, m)
        for s in d.get("similar", []):
            assert s in known and s != slug, (slug, s)
        if d.get("kind", "disease") != "healthy" and "symptoms" in d:
            assert len(d["symptoms"]) > 40, slug  # agronomist-readable, not a stub


def test_seed_core_loads_everything_as_draft(db_session):
    assert db_session.scalar(select(func.count(Crop.id))) == len(CROPS)
    assert db_session.scalar(select(func.count(Disease.id))) == len(DISEASES)
    # content goes live only after agronomist review (TZ 10); demo mode publishes it separately
    assert db_session.scalar(select(func.count(Disease.id)).where(Disease.status == "published")) == 0


def _labels(n: int) -> list[Label]:
    return [Label(f"crop{i % 40}", f"label-{i}", "C", "D") for i in range(n)]


def test_gemini_schema_uses_enum_only_for_small_lists(monkeypatch):
    monkeypatch.setattr(get_settings(), "gemini_enum_max", 100)
    eng = GeminiEngine()

    def disease_field(schema):
        return schema.properties["predictions"].items.properties["disease_id"]

    assert disease_field(eng._schema(_labels(20))).enum[-1] == "unknown"
    assert disease_field(eng._schema(_labels(252))).enum is None  # prompt + server validation take over
