from __future__ import annotations

import io
import os
import random
import sqlite3
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="korgon-test-"))
os.environ.update(
    ENV="test",
    DATABASE_URL=f"sqlite:///{(_TMP / 'test.db').as_posix()}",
    REDIS_URL="",
    STORAGE_DIR=str(_TMP / "storage"),
    PHARMACY_ENABLED="true",
    OTP_DEV_ECHO="true",
    DIAGNOSIS_QUEUE="sync",
    DIAGNOSIS_ENGINE="mock",
    JWT_SECRET="test-secret-test-secret-test-secret-123",
    GEMINI_API_KEY="",
    GEMINI_MODEL="test-model",
    SEED_DEMO="false",
    COMMISSION_RATE="0.05",
)

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core import ratelimit  # noqa: E402
from app.db import Base, reset_engine, session_factory  # noqa: E402
from app.engines import keypool, set_engine_override  # noqa: E402
from app.engines.base import EngineResult, Prediction  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_limits():
    from app.services import runtime_settings

    ratelimit.reset_memory()
    keypool.reset_memory()
    runtime_settings.invalidate()
    yield
    runtime_settings.invalidate()


@pytest.fixture(scope="session")
def _seeded_template() -> Path:
    """Schema + catalogue (55 crops, ~250 labels) built once; every test starts from a copy of it."""
    import app.models  # noqa: F401
    from app.seed import seed_core

    template = _TMP / "template.db"
    engine = create_engine(f"sqlite:///{template.as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        seed_core(s)
    engine.dispose()
    return template


@pytest.fixture()
def db_session(_seeded_template):
    reset_engine()
    src, dst = sqlite3.connect(_seeded_template), sqlite3.connect(_TMP / "test.db")
    try:
        src.backup(dst)
    finally:
        src.close()
        dst.close()
    s = session_factory()()
    yield s
    s.close()


@pytest.fixture()
def client(db_session):
    from app.main import app

    ratelimit.reset_memory()
    keypool.reset_memory()
    set_engine_override(None)
    with TestClient(app) as c:
        yield c
    set_engine_override(None)


def email_for(ident: str) -> str:
    """Tests identify users by short handles; "+998901112233" -> "u998901112233@test.uz"."""
    if "@" in ident:
        return ident
    return f"u{''.join(ch for ch in ident if ch.isdigit())}@test.uz"


def login(client: TestClient, ident: str, consents=("external_ai", "terms")) -> dict:
    email = email_for(ident)
    r = client.post("/api/auth/otp/request", json={"email": email})
    assert r.status_code == 200, r.text
    code = r.json()["dev_code"]
    r = client.post("/api/auth/otp/verify", json={"email": email, "code": code, "consents": list(consents)})
    assert r.status_code == 200, r.text
    ratelimit.reset_memory()
    return {"Authorization": f"Bearer {r.json()['token']}"}


def make_user(db, ident: str, role: str, **kw):
    from app.models import Consent, User

    u = User(email=email_for(ident), phone=kw.get("phone"), role=role, name=kw.get("name", role),
             region="toshkent_vil", district=kw.get("district", "qibray"), farm_type=kw.get("farm_type", "household"))
    u.consents = [Consent(kind=k, version="t") for k in ("external_ai", "terms")]
    db.add(u)
    db.commit()
    return u


def leaf_jpeg(seed: int = 0, size=(640, 480), exif_gps: bool = False) -> bytes:
    """Textured green image: passes quality checks (bright enough, sharp)."""
    rng = np.random.default_rng(seed)
    arr = np.zeros((size[1], size[0], 3), dtype=np.uint8)
    arr[..., 1] = 120 + rng.integers(0, 100, (size[1], size[0]))
    arr[..., 0] = 40 + rng.integers(0, 60, (size[1], size[0]))
    arr[..., 2] = 30 + rng.integers(0, 40, (size[1], size[0]))
    img = Image.fromarray(arr)
    out = io.BytesIO()
    if exif_gps:
        exif = Image.Exif()
        exif[0x010F] = "PhoneMaker"  # Make
        gps = {1: "N", 2: (41.0, 18.0, 0.0), 3: "E", 4: (69.0, 16.0, 0.0)}
        exif[0x8825] = gps
        img.save(out, format="JPEG", exif=exif.tobytes())
    else:
        img.save(out, format="JPEG", quality=92)
    return out.getvalue()


def dark_jpeg() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (640, 480), (5, 8, 6)).save(out, format="JPEG")
    return out.getvalue()


def flat_jpeg() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (640, 480), (90, 140, 80)).save(out, format="JPEG")
    return out.getvalue()


class FakeEngine:
    def __init__(self, name="fake", version="fake-1", available=True, result=None, error=None, is_plant=True):
        self.name, self.version, self.available = name, version, available
        self._result = result or []
        self._error = error
        self._is_plant = is_plant
        self.calls = 0

    def predict(self, images, candidates):
        self.calls += 1
        self.last_candidates = list(candidates)
        return EngineResult(
            engine=self.name,
            version=self.version,
            top_k=[Prediction(*p) for p in self._result],
            is_plant=self._is_plant,
            error=self._error,
            latency_ms=7,
            reasoning_short="test",
        )


@pytest.fixture()
def fake_engine():
    def _set(**kw):
        e = FakeEngine(**kw)
        set_engine_override(e)
        return e

    yield _set
    set_engine_override(None)


@pytest.fixture()
def rnd():
    return random.Random(1)
