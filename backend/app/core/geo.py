"""Regions of Uzbekistan and districts of the pilot region (Toshkent viloyati).

District centre coordinates are APPROXIMATE (used only to place markers on the M7 map and to
sort pharmacies by distance). Verify before using them for anything else.
"""

from __future__ import annotations

import math

PILOT_REGION = "toshkent_vil"

REGIONS: list[dict] = [
    {"id": "toshkent_sh", "uz": "Toshkent shahri", "ru": "г. Ташкент"},
    {"id": "toshkent_vil", "uz": "Toshkent viloyati", "ru": "Ташкентская область"},
    {"id": "andijon", "uz": "Andijon viloyati", "ru": "Андижанская область"},
    {"id": "buxoro", "uz": "Buxoro viloyati", "ru": "Бухарская область"},
    {"id": "fargona", "uz": "Farg'ona viloyati", "ru": "Ферганская область"},
    {"id": "jizzax", "uz": "Jizzax viloyati", "ru": "Джизакская область"},
    {"id": "xorazm", "uz": "Xorazm viloyati", "ru": "Хорезмская область"},
    {"id": "namangan", "uz": "Namangan viloyati", "ru": "Наманганская область"},
    {"id": "navoiy", "uz": "Navoiy viloyati", "ru": "Навоийская область"},
    {"id": "qashqadaryo", "uz": "Qashqadaryo viloyati", "ru": "Кашкадарьинская область"},
    {"id": "qoraqalpogiston", "uz": "Qoraqalpog'iston Respublikasi", "ru": "Республика Каракалпакстан"},
    {"id": "samarqand", "uz": "Samarqand viloyati", "ru": "Самаркандская область"},
    {"id": "sirdaryo", "uz": "Sirdaryo viloyati", "ru": "Сырдарьинская область"},
    {"id": "surxondaryo", "uz": "Surxondaryo viloyati", "ru": "Сурхандарьинская область"},
]

DISTRICTS: list[dict] = [
    {"id": "bekobod", "uz": "Bekobod tumani", "ru": "Бекабадский район", "lat": 40.25, "lng": 69.25},
    {"id": "boka", "uz": "Bo'ka tumani", "ru": "Букинский район", "lat": 40.81, "lng": 69.20},
    {"id": "bostonliq", "uz": "Bo'stonliq tumani", "ru": "Бостанлыкский район", "lat": 41.56, "lng": 69.77},
    {"id": "chinoz", "uz": "Chinoz tumani", "ru": "Чиназский район", "lat": 40.94, "lng": 68.76},
    {"id": "qibray", "uz": "Qibray tumani", "ru": "Кибрайский район", "lat": 41.39, "lng": 69.47},
    {"id": "ohangaron", "uz": "Ohangaron tumani", "ru": "Ахангаранский район", "lat": 40.95, "lng": 69.62},
    {"id": "oqqorgon", "uz": "Oqqo'rg'on tumani", "ru": "Аккурганский район", "lat": 40.88, "lng": 69.05},
    {"id": "parkent", "uz": "Parkent tumani", "ru": "Паркентский район", "lat": 41.29, "lng": 69.68},
    {"id": "piskent", "uz": "Piskent tumani", "ru": "Пскентский район", "lat": 40.90, "lng": 69.35},
    {"id": "quyichirchiq", "uz": "Quyichirchiq tumani", "ru": "Куйичирчикский район", "lat": 40.84, "lng": 68.95},
    {"id": "ortachirchiq", "uz": "O'rtachirchiq tumani", "ru": "Уртачирчикский район", "lat": 41.05, "lng": 69.33},
    {"id": "yuqorichirchiq", "uz": "Yuqorichirchiq tumani", "ru": "Юкоричирчикский район", "lat": 41.25, "lng": 69.55},
    {"id": "yangiyol", "uz": "Yangiyo'l tumani", "ru": "Янгиюльский район", "lat": 41.11, "lng": 69.05},
    {"id": "zangiota", "uz": "Zangiota tumani", "ru": "Зангиатинский район", "lat": 41.22, "lng": 69.15},
    {"id": "toshkent_t", "uz": "Toshkent tumani", "ru": "Ташкентский район", "lat": 41.40, "lng": 69.20},
    {"id": "angren", "uz": "Angren shahri", "ru": "г. Ангрен", "lat": 41.02, "lng": 70.14},
    {"id": "olmaliq", "uz": "Olmaliq shahri", "ru": "г. Алмалык", "lat": 40.84, "lng": 69.60},
    {"id": "chirchiq", "uz": "Chirchiq shahri", "ru": "г. Чирчик", "lat": 41.47, "lng": 69.58},
    {"id": "nurafshon", "uz": "Nurafshon shahri", "ru": "г. Нурафшан", "lat": 41.04, "lng": 69.36},
]

REGION_IDS = {r["id"] for r in REGIONS}
DISTRICT_IDS = {d["id"] for d in DISTRICTS}
_DISTRICT_BY_ID = {d["id"]: d for d in DISTRICTS}


def district(district_id: str | None) -> dict | None:
    return _DISTRICT_BY_ID.get(district_id or "")


def distance_km(a: str | None, lat: float | None, lng: float | None) -> float | None:
    """Great-circle distance between a district centre and a point."""
    d = district(a)
    if not d or lat is None or lng is None:
        return None
    r = 6371.0
    p1, p2 = math.radians(d["lat"]), math.radians(lat)
    dp, dl = p2 - p1, math.radians(lng - d["lng"])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(h)), 1)
