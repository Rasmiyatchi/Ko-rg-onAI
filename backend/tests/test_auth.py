"""M1 with e-mail login (owner decision 2026-12-01): code by e-mail, consent on registration, limits."""

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.core import mailer
from app.models import Consent, OtpCode, User
from tests.conftest import login, make_user


@pytest.fixture()
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr("app.services.otp.send_email", lambda to, subject, text, html=None: sent.append((to, subject, text)))
    return sent


def test_email_login_registers_user_with_dated_consent(client, db_session, outbox):
    r = client.post("/api/auth/otp/request", json={"email": "  Fermer.Ali@Gmail.com "})
    assert r.status_code == 200 and r.json()["sent"] is True
    code = r.json()["dev_code"]
    to, subject, text = outbox[0]
    assert to == "fermer.ali@gmail.com" and code in subject and code in text
    # new user without consent: refused, the code stays valid
    r = client.post("/api/auth/otp/verify", json={"email": "fermer.ali@gmail.com", "code": code})
    assert r.status_code == 400 and r.json()["detail"]["error"] == "consent_required"
    r = client.post("/api/auth/otp/verify",
                    json={"email": "FERMER.ALI@gmail.com", "code": code, "consents": ["external_ai", "terms"]})
    assert r.status_code == 200
    body = r.json()
    assert body["is_new"] and body["user"]["role"] == "farmer"
    assert body["user"]["email"] == "fermer.ali@gmail.com" and body["user"]["phone"] is None
    consents = db_session.scalars(select(Consent)).all()
    assert {c.kind for c in consents} == {"external_ai", "terms"} and all(c.accepted_at for c in consents)
    me = client.get("/api/me", headers={"Authorization": f"Bearer {body['token']}"}).json()
    assert me["email"] == "fermer.ali@gmail.com"


def test_existing_user_logs_in_without_new_consent(client, db_session, outbox):
    make_user(db_session, "agro@test.uz", "agronomist")
    code = client.post("/api/auth/otp/request", json={"email": "agro@test.uz"}).json()["dev_code"]
    r = client.post("/api/auth/otp/verify", json={"email": "agro@test.uz", "code": code})
    assert r.status_code == 200 and r.json()["is_new"] is False and r.json()["user"]["role"] == "agronomist"


@pytest.mark.parametrize("bad", ["", "ali", "ali@", "@gmail.com", "ali@gmail", "ali gmail@x.uz", "a..b@x.uz", "x" * 250 + "@a.uz"])
def test_invalid_email_rejected(client, outbox, bad):
    r = client.post("/api/auth/otp/request", json={"email": bad})
    assert r.status_code == 400 and r.json()["detail"]["error"] == "invalid_email"
    assert outbox == []


def test_one_code_per_minute_per_address(client, outbox):
    assert client.post("/api/auth/otp/request", json={"email": "a@test.uz"}).status_code == 200
    r = client.post("/api/auth/otp/request", json={"email": "A@test.uz"})
    assert r.status_code == 429 and r.json()["detail"]["error"] == "rate_limited" and "Retry-After" in r.headers
    assert len(outbox) == 1


def test_per_ip_limit_stops_mail_flood(client, outbox, monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_otp_per_ip_hour", 3)
    for i in range(3):
        assert client.post("/api/auth/otp/request", json={"email": f"x{i}@test.uz"}).status_code == 200
    r = client.post("/api/auth/otp/request", json={"email": "x9@test.uz"})
    assert r.status_code == 429 and len(outbox) == 3


def test_wrong_code_counts_attempts_and_code_is_hashed(client, db_session, outbox):
    client.post("/api/auth/otp/request", json={"email": "b@test.uz"})
    for _ in range(5):
        r = client.post("/api/auth/otp/verify", json={"email": "b@test.uz", "code": "000000", "consents": ["external_ai", "terms"]})
        assert r.json()["detail"]["error"] in ("otp_invalid", "otp_too_many_attempts")
    r = client.post("/api/auth/otp/verify", json={"email": "b@test.uz", "code": "000000"})
    assert r.json()["detail"]["error"] == "otp_too_many_attempts"
    row = db_session.scalar(select(OtpCode))
    assert row.email == "b@test.uz" and len(row.code_hash) == 64 and not row.code_hash.isdigit()


def test_failed_delivery_does_not_leave_a_valid_code(client, db_session, monkeypatch):
    def boom(*a, **k):
        raise mailer.MailError("send_failed")

    monkeypatch.setattr("app.services.otp.send_email", boom)
    r = client.post("/api/auth/otp/request", json={"email": "c@test.uz"})
    assert r.status_code == 502 and r.json()["detail"]["error"] == "email_send_failed"
    assert db_session.scalar(select(OtpCode)) is None


def test_profile_update_with_optional_contact_phone(client):
    h = login(client, "d@test.uz")
    r = client.put("/api/me", json={"name": "Ali", "phone": "90 123 45 67", "region": "toshkent_vil",
                                    "district": "qibray", "crops": ["tomato", "nonexistent"], "farm_type": "farm"}, headers=h)
    assert r.status_code == 200
    assert r.json()["phone"] == "+998901234567" and r.json()["crops"] == ["tomato"] and r.json()["profile_complete"]
    assert client.put("/api/me", json={"phone": "123"}, headers=h).json()["detail"]["error"] == "invalid_phone"
    assert client.put("/api/me", json={"phone": ""}, headers=h).json()["phone"] is None
    assert client.put("/api/me", json={"district": "mars"}, headers=h).status_code == 400


def test_phone_is_not_unique_anymore(client, db_session):
    make_user(db_session, "e1@test.uz", "farmer", phone="+998901111111")
    make_user(db_session, "e2@test.uz", "farmer", phone="+998901111111")  # same family phone is fine
    assert len(db_session.scalars(select(User).where(User.phone == "+998901111111")).all()) == 2


def test_rbac_on_staff_endpoints(client, db_session):
    farmer = login(client, "f@test.uz")
    assert client.get("/api/agronomist/stats", headers=farmer).status_code == 403
    assert client.get("/api/admin/users", headers=farmer).status_code == 403
    assert client.get("/api/admin/pharmacies", headers=farmer).status_code == 403
    make_user(db_session, "g@test.uz", "agronomist")
    agro = login(client, "g@test.uz")
    assert client.get("/api/agronomist/stats", headers=agro).status_code == 200
    assert client.get("/api/admin/users", headers=agro).status_code == 403
    assert client.get("/api/me").status_code == 401


def test_admin_can_search_users_by_email(client, db_session):
    make_user(db_session, "boss@test.uz", "admin")
    make_user(db_session, "zarina@test.uz", "farmer")
    h = login(client, "boss@test.uz")
    items = client.get("/api/admin/users", params={"q": "zarina"}, headers=h).json()["items"]
    assert [u["email"] for u in items] == ["zarina@test.uz"]


def test_blocked_user_cannot_login(client, db_session):
    u = make_user(db_session, "h@test.uz", "farmer")
    u.is_active = False
    db_session.commit()
    code = client.post("/api/auth/otp/request", json={"email": "h@test.uz"}).json()["dev_code"]
    r = client.post("/api/auth/otp/verify", json={"email": "h@test.uz", "code": code})
    assert r.status_code == 403 and r.json()["detail"]["error"] == "user_blocked"
