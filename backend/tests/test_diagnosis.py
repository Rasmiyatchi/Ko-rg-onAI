"""M2 / M4 / M5 integration: the safety rules of TZ section 10."""

from sqlalchemy import select

from app.models import Diagnosis, Disease, Treatment
from app.models.catalog import TREATMENT_APPROVED
from tests.conftest import dark_jpeg, leaf_jpeg, login

LB = ("tomato", "tomato-late-blight")


def post_image(client, h, data=None, n=1):
    files = [("images", (f"leaf{i}.jpg", data or leaf_jpeg(i), "image/jpeg")) for i in range(n)]
    return client.post("/api/diagnoses", files=files, headers=h)


def approve_all_for(db, slug):
    d = db.scalar(select(Disease).where(Disease.slug == slug))
    for t in d.treatments:
        t.status = TREATMENT_APPROVED
    db.commit()
    return d


def test_confident_diagnosis_saves_tz46_fields_and_shows_only_approved(client, db_session, fake_engine):
    fake_engine(result=[(*LB, 0.91), ("tomato", "tomato-early-blight", 0.05)])
    d = db_session.scalar(select(Disease).where(Disease.slug == "tomato-late-blight"))
    # one approved agrotechnical, one approved chemical WITHOUT registry_no, one draft chemical
    agro = d.treatments[0]
    agro.status = TREATMENT_APPROVED
    db_session.add(Treatment(disease_id=d.id, method="chemical", title_uz="X", product_name="X", dosage="1",
                             status=TREATMENT_APPROVED))
    db_session.add(Treatment(disease_id=d.id, method="chemical", title_uz="Y", product_name="Y", dosage="1",
                             registry_no="R-1", status="draft"))
    db_session.commit()

    h = login(client, "+998901000001")
    r = post_image(client, h, n=2)
    assert r.status_code == 202
    body = client.get(f"/api/diagnoses/{r.json()['id']}", headers=h).json()
    assert body["status"] == "done" and body["outcome"] == "confident"
    assert body["disease"]["slug"] == "tomato-late-blight"
    assert len(body["predictions"]) == 2
    titles = [t["title_uz"] for t in body["treatments"]]
    assert titles == [agro.title_uz]  # unapproved & registry-less chemical never shown
    assert body["treatment_state"] == "ready"
    assert "yorliqni" in body["warning"]["text_uz"]

    dx = db_session.get(Diagnosis, r.json()["id"])
    db_session.refresh(dx)
    assert dx.engine == "fake" and dx.engine_version == "fake-1" and dx.latency_ms == 7
    assert dx.top_predictions[0]["disease_id"] == "tomato-late-blight"
    assert dx.needs_review is False and dx.cache_hit is False
    assert len(dx.images) == 2


def test_no_approved_treatment_says_not_prepared(client, fake_engine):
    fake_engine(result=[(*LB, 0.9)])
    h = login(client, "+998901000002")
    body = client.get(f"/api/diagnoses/{post_image(client, h).json()['id']}", headers=h).json()
    assert body["treatments"] == [] and body["treatment_state"] == "not_prepared"


def test_low_confidence_is_not_detected_and_shows_no_treatment(client, db_session, fake_engine):
    approve_all_for(db_session, "tomato-late-blight")
    fake_engine(result=[(*LB, 0.45)])
    h = login(client, "+998901000003")
    body = client.get(f"/api/diagnoses/{post_image(client, h).json()['id']}", headers=h).json()
    assert body["outcome"] == "not_detected"
    assert body["treatments"] == [] and body["disease"] is None


def test_bad_quality_is_rejected_before_engine(client, fake_engine):
    eng = fake_engine(result=[(*LB, 0.9)])
    h = login(client, "+998901000004")
    body = client.get(f"/api/diagnoses/{post_image(client, h, data=dark_jpeg()).json()['id']}", headers=h).json()
    assert body["outcome"] == "bad_quality" and body["quality_issues"] == ["too_dark"]
    assert eng.calls == 0


def test_same_photo_hits_cache(client, fake_engine):
    eng = fake_engine(result=[(*LB, 0.9)])
    h = login(client, "+998901000005")
    img = leaf_jpeg(42)
    a = client.get(f"/api/diagnoses/{post_image(client, h, data=img).json()['id']}", headers=h).json()
    b = client.get(f"/api/diagnoses/{post_image(client, h, data=img).json()['id']}", headers=h).json()
    assert eng.calls == 1
    assert a["cache_hit"] is False and b["cache_hit"] is True and b["outcome"] == "confident"


def test_engine_busy_is_a_clean_failure(client, fake_engine):
    fake_engine(error="busy")
    h = login(client, "+998901000006")
    r = post_image(client, h)
    assert r.status_code == 202
    body = client.get(f"/api/diagnoses/{r.json()['id']}", headers=h).json()
    assert body["status"] == "failed" and body["error_code"] == "busy"
    assert "Traceback" not in str(body)


def test_users_see_only_their_own_diagnoses_and_images(client, fake_engine):
    fake_engine(result=[(*LB, 0.9)])
    a = login(client, "+998901000007")
    b = login(client, "+998901000008")
    dx = client.get(f"/api/diagnoses/{post_image(client, a).json()['id']}", headers=a).json()
    assert client.get(f"/api/diagnoses/{dx['id']}", headers=b).status_code == 404
    assert client.get(f"/api/diagnoses/{dx['id']}/images/{dx['image_ids'][0]}", headers=b).status_code == 404
    img = client.get(f"/api/diagnoses/{dx['id']}/images/{dx['image_ids'][0]}", headers=a)
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg"
    assert client.get("/api/diagnoses", headers=b).json()["total"] == 0
    assert client.get("/api/diagnoses", headers=a).json()["total"] == 1


def test_consent_and_rate_limit(client, fake_engine):
    fake_engine(result=[(*LB, 0.9)])
    h = login(client, "+998901000009")
    client.post("/api/me/consents", json={"kind": "training_use", "accepted": True}, headers=h)
    for i in range(10):
        assert post_image(client, h, data=leaf_jpeg(100 + i)).status_code == 202
    r = post_image(client, h, data=leaf_jpeg(200))
    assert r.status_code == 429


def test_not_an_image_is_400(client):
    h = login(client, "+998901000010")
    r = client.post("/api/diagnoses", files=[("images", ("x.jpg", b"hello", "image/jpeg"))], headers=h)
    assert r.status_code == 400 and r.json()["detail"]["error"] == "not_image"


def test_mock_engine_end_to_end(client):
    h = login(client, "+998901000011")
    body = client.get(f"/api/diagnoses/{post_image(client, h).json()['id']}", headers=h).json()
    assert body["status"] == "done" and body["engine"] == "mock"


def test_chosen_crop_narrows_the_closed_list_and_has_its_own_cache(client, fake_engine):
    eng = fake_engine(result=[("cucumber", "cucumber-downy-mildew", 0.9)])
    h = login(client, "+998901000031")
    img = leaf_jpeg(77)
    files = [("images", ("leaf.jpg", img, "image/jpeg"))]
    r = client.post("/api/diagnoses", files=files, data={"crop": "cucumber"}, headers=h)
    assert r.status_code == 202
    body = client.get(f"/api/diagnoses/{r.json()['id']}", headers=h).json()
    assert body["crop_hint"] == "cucumber" and body["outcome"] == "confident"
    assert {c.crop_id for c in eng.last_candidates} == {"cucumber"} and len(eng.last_candidates) >= 2
    # the same photo without a crop is a different question: not answered from the cucumber cache
    client.post("/api/diagnoses", files=files, headers=h)
    assert eng.calls == 2 and len({c.crop_id for c in eng.last_candidates}) > 10
    # and the same photo with the same crop again comes from the cache
    client.post("/api/diagnoses", files=files, data={"crop": "cucumber"}, headers=h)
    assert eng.calls == 2


def test_unknown_crop_is_rejected(client, fake_engine):
    fake_engine(result=[(*LB, 0.9)])
    h = login(client, "+998901000032")
    r = client.post("/api/diagnoses", files=[("images", ("l.jpg", leaf_jpeg(5), "image/jpeg"))],
                    data={"crop": "banana-from-mars"}, headers=h)
    assert r.status_code == 400 and r.json()["detail"]["error"] == "invalid_crop"


def test_config_lists_what_our_own_model_knows(client, tmp_path, monkeypatch):
    from app.config import get_settings

    card = tmp_path / "model_v9.json"
    card.write_text('{"version": "9", "labels": [{"crop_id": "cucumber", "disease_id": "cucumber-healthy"},'
                    ' {"crop_id": "cucumber", "disease_id": "cucumber-downy-mildew"}]}', encoding="utf-8")
    monkeypatch.setattr(get_settings(), "local_model_path", str(tmp_path / "model_v9.onnx"))
    monkeypatch.setattr(get_settings(), "diagnosis_engine", "hybrid")
    cfg = client.get("/api/config").json()
    assert cfg["model"] == {"version": "9", "crops": {"cucumber": ["cucumber-healthy", "cucumber-downy-mildew"]}}
    assert cfg["gemini_available"] is False

