"""M3 encyclopedia, M4 approval workflow, M6 feedback, M7 map."""

from sqlalchemy import select

from app.models import Crop, Diagnosis, DiagnosisFeedback, Disease
from tests.conftest import leaf_jpeg, login, make_user


def staff(client, db, phone="+998902000001", role="agronomist"):
    make_user(db, phone, role)
    return login(client, phone)


def publish(client, h, db, slug):
    d = db.scalar(select(Disease).where(Disease.slug == slug))
    client.post(f"/api/agronomist/crops/{d.crop_id}/publish", json={"published": True}, headers=h)
    assert client.post(f"/api/agronomist/diseases/{d.id}/publish", json={"published": True}, headers=h).status_code == 200
    return d


def test_drafts_are_invisible_until_published(client, db_session):
    assert client.get("/api/crops").json() == []
    assert client.get("/api/diseases/tomato-late-blight").status_code == 404
    h = staff(client, db_session)
    publish(client, h, db_session, "tomato-late-blight")
    assert [c["slug"] for c in client.get("/api/crops").json()] == ["tomato"]
    d = client.get("/api/diseases/tomato-late-blight").json()
    assert d["symptoms_uz"] and d["treatments"] == [] and d["treatment_state"] == "not_prepared"


def test_search_latin_cyrillic_and_russian(client, db_session):
    h = staff(client, db_session)
    for slug in ("wheat-yellow-rust", "tomato-late-blight"):
        publish(client, h, db_session, slug)
    for q in ("bug'doy", "bugʻdoy", "буғдой", "пшеница"):
        assert [c["slug"] for c in client.get("/api/search", params={"q": q}).json()["crops"]] == ["wheat"], q
    for q in ("fitoftoroz", "Фитофтороз", "phytophthora"):
        hits = [d["slug"] for d in client.get("/api/search", params={"q": q}).json()["diseases"]]
        assert "tomato-late-blight" in hits, q


def test_treatment_approval_rules(client, db_session):
    h = staff(client, db_session)
    d = publish(client, h, db_session, "tomato-late-blight")
    t = client.post("/api/agronomist/treatments", json={"disease_id": d.id, "method": "chemical",
                                                       "title_uz": "Fungitsid", "product_name": "P"}, headers=h).json()
    # chemical without registry number / dose cannot be approved (rules 10.2, 10.5)
    r = client.post(f"/api/agronomist/treatments/{t['id']}/approve", headers=h)
    assert r.json()["detail"]["error"] == "registry_no_required"
    client.put(f"/api/agronomist/treatments/{t['id']}", json={"registry_no": "R-77"}, headers=h)
    assert client.post(f"/api/agronomist/treatments/{t['id']}/approve", headers=h).json()["detail"]["error"] == "dosage_required"
    client.put(f"/api/agronomist/treatments/{t['id']}", json={"dosage": "yorliq bo'yicha 1 l/ga"}, headers=h)
    assert client.post(f"/api/agronomist/treatments/{t['id']}/approve", headers=h).status_code == 200
    assert [x["id"] for x in client.get("/api/diseases/tomato-late-blight").json()["treatments"]] == [t["id"]]
    # editing an approved record hides it again until re-approved
    client.put(f"/api/agronomist/treatments/{t['id']}", json={"dosage": "boshqa"}, headers=h)
    assert client.get("/api/diseases/tomato-late-blight").json()["treatments"] == []


def test_household_vs_farm_filter(client, db_session):
    h = staff(client, db_session)
    d = publish(client, h, db_session, "tomato-late-blight")
    t = client.post("/api/agronomist/treatments", json={"disease_id": d.id, "method": "agrotechnical",
                                                       "title_uz": "Faqat fermer", "applicable_to": "farm"}, headers=h).json()
    client.post(f"/api/agronomist/treatments/{t['id']}/approve", headers=h)
    farmer = login(client, "+998902000009")  # default farm_type=household
    ids = [x["id"] for x in client.get("/api/diseases/tomato-late-blight", headers=farmer).json()["treatments"]]
    assert t["id"] not in ids
    client.put("/api/me", json={"farm_type": "farm"}, headers=farmer)
    ids = [x["id"] for x in client.get("/api/diseases/tomato-late-blight", headers=farmer).json()["treatments"]]
    assert t["id"] in ids


def test_agronomist_feedback_is_saved_and_clears_review(client, db_session, fake_engine):
    fake_engine(result=[("tomato", "tomato-late-blight", 0.9)])
    farmer = login(client, "+998902000002")
    dx_id = client.post("/api/diagnoses", files=[("images", ("a.jpg", leaf_jpeg(), "image/jpeg"))], headers=farmer).json()["id"]
    dx = db_session.get(Diagnosis, dx_id)
    dx.needs_review = True
    db_session.commit()
    h = staff(client, db_session)
    queue = client.get("/api/agronomist/diagnoses", params={"needs_review": True}, headers=h).json()
    assert [i["id"] for i in queue["items"]] == [dx_id]
    other = db_session.scalar(select(Disease).where(Disease.slug == "tomato-early-blight"))
    r = client.post(f"/api/agronomist/diagnoses/{dx_id}/feedback",
                    json={"verdict": "other_disease", "correct_disease_id": other.id, "comment": "alternarioz"}, headers=h)
    assert r.status_code == 200
    fb = db_session.scalar(select(DiagnosisFeedback))
    assert fb.verdict == "other_disease" and fb.correct_disease_id == other.id
    db_session.refresh(dx)
    assert dx.needs_review is False
    assert client.get("/api/agronomist/stats", headers=h).json()["feedback"] == {"other_disease": 1}


def test_map_aggregates_confident_diagnoses(client, db_session, fake_engine):
    fake_engine(result=[("tomato", "tomato-late-blight", 0.9)])
    h = login(client, "+998902000003")
    client.put("/api/me", json={"region": "toshkent_vil", "district": "parkent"}, headers=h)
    for i in range(3):
        client.post("/api/diagnoses", files=[("images", ("a.jpg", leaf_jpeg(300 + i), "image/jpeg"))], headers=h)
    summary = client.get("/api/map/summary", headers=h).json()
    parkent = next(d for d in summary["districts"] if d["id"] == "parkent")
    assert parkent["total"] == 3 and parkent["risk"] == "medium"
    assert parkent["top"][0]["disease"]["slug"] == "tomato-late-blight"
    rows = client.get("/api/map/stats", headers=h).json()
    assert rows[0]["district"] == "parkent" and rows[0]["count"] == 3


def test_crop_create_validates_slug(client, db_session):
    h = staff(client, db_session)
    assert client.post("/api/agronomist/crops", json={"slug": "Bad Slug", "name_uz": "X"}, headers=h).status_code == 400
    assert client.post("/api/agronomist/crops", json={"slug": "melon", "name_uz": "Qovun"}, headers=h).status_code == 409  # seeded
    assert client.post("/api/agronomist/crops", json={"slug": "kiwano", "name_uz": "Kivano"}, headers=h).status_code == 200
    assert db_session.scalar(select(Crop).where(Crop.slug == "kiwano")).search_text


def test_chat_fails_over_between_keys(client, db_session, monkeypatch):
    from types import SimpleNamespace

    from app.config import get_settings
    from tests.test_engines import _quota

    s = get_settings()
    monkeypatch.setattr(s, "diagnosis_engine", "gemini")
    monkeypatch.setattr(s, "gemini_model", "test-model")
    monkeypatch.setattr(s, "gemini_api_key", "chat-key-0001")
    monkeypatch.setattr(s, "gemini_api_keys", "chat-key-0002")
    used = []

    def fake_client(key, timeout):
        def send_message(msg):
            used.append(key)
            if key == "chat-key-0001":
                raise _quota()
            return SimpleNamespace(text=f"javob ({msg})")

        return SimpleNamespace(chats=SimpleNamespace(create=lambda **kw: SimpleNamespace(send_message=send_message)))

    monkeypatch.setattr("app.routers.chat.make_client", fake_client)
    h = login(client, "chat@test.uz")
    r = client.post("/api/chat", json={"message": "salom", "history": []}, headers=h)
    assert r.status_code == 200 and r.json()["text"] == "javob (salom)"
    assert used == ["chat-key-0001", "chat-key-0002"]
