import pytest

from app.config import get_settings
from app.engines import keypool
from app.engines.keypool import KeyPool, NoKeyAvailable, classify
from tests.test_engines import _quota


def test_settings_merge_primary_and_backups(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "gemini_api_key", "AAA1")
    monkeypatch.setattr(s, "gemini_api_keys", " BBB2 ,AAA1;CCC3\nDDD4, ")
    assert s.gemini_keys == ["AAA1", "BBB2", "CCC3", "DDD4"]


@pytest.mark.parametrize("exc,kind,cool", [
    (_quota(), "quota", 60),
    (_quota(message="Quota exceeded for metric: GenerateRequestsPerDayPerProjectPerModel"), "quota", 3600),
    (_quota(message="quota", status="RESOURCE_EXHAUSTED retryDelay: '17s'"), "quota", 17),
    (_quota(400, "INVALID_ARGUMENT", "API key not valid. API_KEY_INVALID"), "invalid", 3600),
    (_quota(403, "PERMISSION_DENIED", "denied"), "invalid", 3600),
    (_quota(503, "UNAVAILABLE", "overloaded"), "server", 0),
    (_quota(400, "INVALID_ARGUMENT", "bad image"), "other", 0),
])
def test_classify(exc, kind, cool):
    assert classify(exc) == (kind, cool)


def test_all_keys_paused_raises_and_never_logs_raw_key(monkeypatch, caplog):
    monkeypatch.setattr(keypool, "MAX_WAIT_FOR_SHORT_COOLDOWN_SEC", 0)
    pool = KeyPool(["SECRET-KEY-AAAA1111", "SECRET-KEY-BBBB2222"])

    def fn(key):
        raise _quota()

    with pytest.raises(NoKeyAvailable):
        pool.run(fn)
    assert "SECRET-KEY" not in caplog.text and "…1111" in caplog.text
    assert [k["status"] for k in pool.status()] == ["cooling", "cooling"]


def test_per_key_rpm_moves_to_next_key(monkeypatch):
    monkeypatch.setattr(get_settings(), "gemini_rpm", 1)
    pool = KeyPool(["k1", "k2"])
    used = [pool.run(lambda k: k), pool.run(lambda k: k)]
    assert used == ["k1", "k2"]  # k1 used its 1 request/minute -> k2


def test_no_keys():
    with pytest.raises(NoKeyAvailable):
        KeyPool([]).run(lambda k: k)
