"""M7 regional risk map: simple aggregation of confident diagnoses — disease x district x week.

Weather data is a later stage (TZ M7). Risk level is a plain count heuristic, clearly a stub.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.geo import DISTRICTS, PILOT_REGION
from app.db import get_db, utcnow
from app.deps import get_current_user
from app.models import Diagnosis, Disease, User
from app.models.diagnosis import OUT_CONFIDENT
from app.serializers import disease_out

router = APIRouter(prefix="/api/map", tags=["map"])


def _rows(db: Session, weeks: int):
    since = utcnow() - timedelta(weeks=weeks)
    stmt = (
        select(Diagnosis.district, Diagnosis.created_at, Disease)
        .join(Disease, Diagnosis.disease_id == Disease.id)
        .where(
            Diagnosis.outcome == OUT_CONFIDENT,
            Diagnosis.district.is_not(None),
            Disease.is_healthy.is_(False),
            Diagnosis.created_at >= since,
        )
    )
    return db.execute(stmt).all()


@router.get("/stats")
def stats(weeks: int = Query(8, ge=1, le=52), _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    counter: Counter = Counter()
    for district, created, disease in _rows(db, weeks):
        week_start = (created - timedelta(days=created.weekday())).date().isoformat()
        counter[(district, disease.slug, week_start)] += 1
    return [
        {"district": d, "disease_id": s, "week": w, "count": c}
        for (d, s, w), c in sorted(counter.items(), key=lambda x: (x[0][2], x[0][0]))
    ]


@router.get("/summary")
def summary(weeks: int = Query(4, ge=1, le=52), _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    per: dict[str, Counter] = defaultdict(Counter)
    diseases: dict[str, Disease] = {}
    for district, _created, disease in _rows(db, weeks):
        per[district][disease.slug] += 1
        diseases[disease.slug] = disease
    out = []
    for d in DISTRICTS:
        c = per.get(d["id"], Counter())
        total = sum(c.values())
        out.append(
            {
                **d,
                "total": total,
                "risk": "high" if total >= 10 else "medium" if total >= 3 else "low" if total else "none",
                "top": [{"disease": disease_out(diseases[s]), "count": n} for s, n in c.most_common(3)],
            }
        )
    return {"region": PILOT_REGION, "weeks": weeks, "districts": out}
