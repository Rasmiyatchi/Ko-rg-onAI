"""TZ 4.3 (Gemini rules) and 4.5 (hybrid routing) — every branch."""

import json

import pytest

from app.config import get_settings
from app.engines.base import ERR_BUSY, ERR_INVALID, Label
from app.engines.gemini import GeminiEngine, InvalidResponse, parse_response
from app.engines.hybrid import HybridEngine
from app.services.diagnosis import decide_outcome
from tests.conftest import FakeEngine

CANDS = [
    Label("tomato", "tomato-late-blight", "Pomidor", "Fitoftoroz"),
    Label("tomato", "tomato-early-blight", "Pomidor", "Alternarioz"),
    Label("tomato", "tomato-healthy", "Pomidor", "Sog'lom"),
]


# ------------------------------------------------------------------ Gemini response parsing
def test_parse_valid_and_sorted():
    is_plant, preds, why = parse_response(json.dumps({
        "is_plant": True, "reasoning_short": "dog'lar",
        "predictions": [{"crop_id": "tomato", "disease_id": "tomato-early-blight", "confidence": 0.2},
                        {"crop_id": "tomato", "disease_id": "tomato-late-blight", "confidence": 0.7}],
    }), CANDS)
    assert is_plant and why == "dog'lar"
    assert [p.disease_id for p in preds] == ["tomato-late-blight", "tomato-early-blight"]


def test_parse_rejects_free_text_disease():
    with pytest.raises(InvalidResponse):
        parse_response(json.dumps({"is_plant": True, "predictions": [
            {"crop_id": "tomato", "disease_id": "Pomidor kuyishi", "confidence": 0.9}]}), CANDS)


def test_parse_unknown_and_percent_confidence():
    _, preds, _ = parse_response(json.dumps({"is_plant": True, "predictions": [
        {"crop_id": "unknown", "disease_id": "unknown", "confidence": 85}]}), CANDS)
    assert preds[0].disease_id == "unknown" and preds[0].confidence == 0.85


def test_parse_crop_is_taken_from_closed_list():
    _, preds, _ = parse_response(json.dumps({"is_plant": True, "predictions": [
        {"crop_id": "potato", "disease_id": "tomato-late-blight", "confidence": 0.9}]}), CANDS)
    assert preds[0].crop_id == "tomato"


def test_gemini_retries_invalid_json_exactly_once(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "gemini_api_key", "k")
    eng = GeminiEngine()
    calls = []
    monkeypatch.setattr(eng, "_call_with_backoff", lambda imgs, c: calls.append(1) or "not json")
    res = eng.predict([b"x"], CANDS)
    assert res.error == ERR_INVALID and len(calls) == 2


def _quota(code=429, status="RESOURCE_EXHAUSTED", message="quota"):
    from google.genai import errors

    cls = errors.ClientError if code < 500 else errors.ServerError
    return cls(code, {"error": {"code": code, "message": message, "status": status}})


def test_gemini_single_key_429_is_busy_without_hammering(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "gemini_api_key", "k-primary-0001")
    monkeypatch.setattr(s, "gemini_api_keys", "")
    eng = GeminiEngine()
    calls = []

    def boom(imgs, c, key):
        calls.append(key)
        raise _quota()

    monkeypatch.setattr(eng, "_call", boom)
    res = eng.predict([b"x"], CANDS)
    assert res.error == ERR_BUSY and calls == ["k-primary-0001"]  # key paused (60 s), no retry storm


def test_gemini_fails_over_to_backup_key(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "gemini_api_key", "k-primary-0001")
    monkeypatch.setattr(s, "gemini_api_keys", "k-backup-0002, k-backup-0003")
    eng = GeminiEngine()
    calls = []
    ok = json.dumps({"is_plant": True, "reasoning_short": "x",
                     "predictions": [{"crop_id": "tomato", "disease_id": "tomato-late-blight", "confidence": 0.8}]})

    def call(imgs, c, key):
        calls.append(key)
        if key == "k-primary-0001":
            raise _quota()
        if key == "k-backup-0002":
            raise _quota(400, "INVALID_ARGUMENT", "API key not valid. Please pass a valid API key. API_KEY_INVALID")
        return ok

    monkeypatch.setattr(eng, "_call", call)
    res = eng.predict([b"x"], CANDS)
    assert res.ok and res.top1.disease_id == "tomato-late-blight"
    assert calls == ["k-primary-0001", "k-backup-0002", "k-backup-0003"]
    # the next request skips both paused keys
    calls.clear()
    assert eng.predict([b"x"], CANDS).ok and calls == ["k-backup-0003"]
    status = {k["label"]: k["status"] for k in eng.pool.status()}
    assert status == {"#1 …0001": "cooling", "#2 …0002": "invalid", "#3 …0003": "ok"}


def test_gemini_server_error_retries_same_key_with_backoff(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "gemini_api_key", "k-primary-0001")
    monkeypatch.setattr(s, "gemini_api_keys", "k-backup-0002")
    monkeypatch.setattr(s, "gemini_backoff_base_sec", 0.0)
    monkeypatch.setattr(s, "gemini_max_retries", 2)
    eng = GeminiEngine()
    calls = []

    def call(imgs, c, key):
        calls.append(key)
        raise _quota(503, "UNAVAILABLE", "model overloaded")

    monkeypatch.setattr(eng, "_call", call)
    assert eng.predict([b"x"], CANDS).error == ERR_BUSY
    assert calls == ["k-primary-0001"] * 3  # overload is not the key's fault


def test_gemini_unavailable_without_key(monkeypatch):
    monkeypatch.setattr(get_settings(), "gemini_api_key", "")
    monkeypatch.setattr(get_settings(), "gemini_api_keys", "")
    assert GeminiEngine().predict([b"x"], CANDS).error == "unavailable"


# ------------------------------------------------------------------ hybrid routing
def H(local, gemini):
    return HybridEngine(local, gemini)


LB, EB = ("tomato", "tomato-late-blight"), ("tomato", "tomato-early-blight")


def test_local_high_confidence_skips_gemini():
    gem = FakeEngine(name="gemini", result=[(*EB, 0.9)])
    res = H(FakeEngine(name="local", result=[(*LB, 0.9)]), gem).predict([b"x"], CANDS)
    assert gem.calls == 0 and res.top1.disease_id == "tomato-late-blight"
    assert decide_outcome(res) == ("confident", False)


def test_mid_confidence_agreement_raises_confidence():
    res = H(FakeEngine(name="local", result=[(*LB, 0.7)]), FakeEngine(name="gemini", result=[(*LB, 0.75)])).predict([b"x"], CANDS)
    assert res.top1.disease_id == "tomato-late-blight"
    assert res.top1.confidence > 0.75
    assert res.details["route"] == "agree"
    assert decide_outcome(res) == ("confident", False)


def test_disagreement_is_uncertain_with_top2_and_review():
    res = H(FakeEngine(name="local", result=[(*LB, 0.7)]), FakeEngine(name="gemini", result=[(*EB, 0.8)])).predict([b"x"], CANDS)
    assert res.uncertain and res.needs_review and len(res.top_k) == 2
    assert decide_outcome(res) == ("uncertain", True)


def test_low_local_calls_gemini_and_both_low_is_not_detected():
    gem = FakeEngine(name="gemini", result=[(*EB, 0.4)])
    res = H(FakeEngine(name="local", result=[(*LB, 0.3)]), gem).predict([b"x"], CANDS)
    assert gem.calls == 1
    assert decide_outcome(res)[0] == "not_detected"


def test_without_local_model_hybrid_is_gemini_only():
    res = H(FakeEngine(name="local", available=False), FakeEngine(name="gemini", result=[(*LB, 0.66)])).predict([b"x"], CANDS)
    assert res.details["route"] == "gemini_only" and decide_outcome(res) == ("confident", False)


def test_gemini_busy_falls_back_to_local_with_review():
    res = H(FakeEngine(name="local", result=[(*LB, 0.7)]), FakeEngine(name="gemini", error=ERR_BUSY)).predict([b"x"], CANDS)
    assert res.ok and res.needs_review and res.top1.disease_id == "tomato-late-blight"


def test_gemini_busy_and_no_local_is_busy_error():
    res = H(FakeEngine(name="local", available=False), FakeEngine(name="gemini", error=ERR_BUSY)).predict([b"x"], CANDS)
    assert res.error == ERR_BUSY


def test_not_plant():
    res = H(FakeEngine(name="local", result=[(*LB, 0.5)]), FakeEngine(name="gemini", is_plant=False)).predict([b"x"], CANDS)
    assert decide_outcome(res) == ("not_plant", False)


def test_threshold_from_config(monkeypatch):
    monkeypatch.setattr(get_settings(), "conf_low", 0.8)
    res = FakeEngine(result=[(*LB, 0.75)]).predict([b"x"], CANDS)
    assert decide_outcome(res)[0] == "not_detected"
