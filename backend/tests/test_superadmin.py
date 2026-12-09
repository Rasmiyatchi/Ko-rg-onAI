"""Super admin panel: role rules, user management, runtime settings, audit log, export, system status, analytics."""

from sqlalchemy import select

from app.models import AuditLog, Crop
from tests.conftest import leaf_jpeg, login, make_user


def superadmin(client, db):
    return login(client, make_user(db, "boss@test.uz", "superadmin").email)


def admin(client, db):
    return login(client, make_user(db, "admin@test.uz", "admin").email)


# ------------------------------------------------------------------ role rules
def test_superadmin_passes_every_role_check_and_admin_cannot_open_superadmin(client, db_session):
    sa = superadmin(client, db_session)
    for url in ("/api/admin/overview", "/api/agronomist/stats", "/api/superadmin/system", "/api/admin/disputes"):
        assert client.get(url, headers=sa).status_code == 200, url
    ad = admin(client, db_session)
    for url in ("/api/superadmin/system", "/api/superadmin/settings", "/api/superadmin/audit",
                "/api/superadmin/export/users.csv"):
        assert client.get(url, headers=ad).status_code == 403, url
    farmer = login(client, "+998905550001")
    assert client.get("/api/admin/analytics", headers=farmer).status_code == 403


def test_only_superadmin_manages_admins(client, db_session):
    ad = admin(client, db_session)
    other_admin = make_user(db_session, "admin2@test.uz", "admin")
    r = client.post("/api/admin/users", json={"email": "x@test.uz", "role": "admin"}, headers=ad)
    assert r.status_code == 403 and r.json()["detail"]["error"] == "superadmin_required"
    assert client.post("/api/admin/users", json={"email": "y@test.uz", "role": "superadmin"}, headers=ad).status_code == 403
    assert client.put(f"/api/admin/users/{other_admin.id}", json={"is_active": False}, headers=ad).status_code == 403
    farmer = make_user(db_session, "f@test.uz", "farmer")
    assert client.put(f"/api/admin/users/{farmer.id}", json={"role": "admin"}, headers=ad).status_code == 403
    # an admin may still manage ordinary roles
    assert client.put(f"/api/admin/users/{farmer.id}", json={"role": "agronomist"}, headers=ad).status_code == 200

    sa = superadmin(client, db_session)
    assert client.put(f"/api/admin/users/{other_admin.id}", json={"is_active": False}, headers=sa).status_code == 200
    assert client.post("/api/admin/users", json={"email": "x@test.uz", "role": "admin"}, headers=sa).status_code == 201


def test_superadmin_cannot_demote_or_block_self(client, db_session):
    sa = superadmin(client, db_session)
    me = client.get("/api/me", headers=sa).json()
    for body in ({"role": "admin"}, {"is_active": False}):
        r = client.put(f"/api/admin/users/{me['id']}", json=body, headers=sa)
        assert r.status_code == 400 and r.json()["detail"]["error"] == "cannot_demote_self"


def test_created_user_logs_in_by_email_and_gives_consent_first(client, db_session):
    ad = admin(client, db_session)
    r = client.post("/api/admin/users", json={"email": " Agro@Test.uz ", "name": "Agronom", "role": "agronomist"},
                    headers=ad)
    assert r.status_code == 201 and r.json()["email"] == "agro@test.uz"
    assert client.post("/api/admin/users", json={"email": "agro@test.uz"}, headers=ad).status_code == 409
    assert client.post("/api/admin/users", json={"email": "not-an-email"}, headers=ad).status_code == 400
    assert client.post("/api/admin/users", json={"email": "z@test.uz", "role": "king"}, headers=ad).status_code == 400

    code = client.post("/api/auth/otp/request", json={"email": "agro@test.uz"}).json()["dev_code"]
    r = client.post("/api/auth/otp/verify", json={"email": "agro@test.uz", "code": code, "consents": []})
    assert r.status_code == 400 and r.json()["detail"]["error"] == "consent_required"
    r = client.post("/api/auth/otp/verify", json={"email": "agro@test.uz", "code": code,
                                                  "consents": ["external_ai", "terms"]})
    assert r.status_code == 200 and r.json()["user"]["role"] == "agronomist"
    assert r.json()["is_new"] is False

    row = db_session.scalar(select(AuditLog).where(AuditLog.action == "user.create"))
    assert row and row.details["role"] == "agronomist" and "agro@test.uz" not in str(row.details)  # masked


# ------------------------------------------------------------------ runtime settings
def test_settings_flow_into_public_config_and_reset(client, db_session):
    sa = superadmin(client, db_session)
    body = {"values": {"contact_telegram": "@korgon_help", "announcement_uz": "Ertaga texnik ishlar",
                       "chat_enabled": False, "commission_rate": 0.07}}
    r = client.put("/api/superadmin/settings", json=body, headers=sa)
    assert r.status_code == 200
    by_key = {s["key"]: s for s in r.json()}
    assert by_key["contact_telegram"]["value"] == "korgon_help" and by_key["contact_telegram"]["overridden"]

    cfg = client.get("/api/config").json()
    assert cfg["contacts"]["telegram"] == "korgon_help"
    assert cfg["announcement"]["uz"] == "Ertaga texnik ishlar" and cfg["chat_enabled"] is False
    farmer = login(client, "+998905550002")
    r = client.post("/api/chat", json={"message": "salom"}, headers=farmer)
    assert r.status_code == 404 and r.json()["detail"]["error"] == "chat_disabled"

    from app.models import Pharmacy
    from app.services.pharmacy import commission_rate_for

    assert commission_rate_for(Pharmacy(commission_rate=None), "pesticide") == 0.07

    r = client.put("/api/superadmin/settings", json={"values": {"chat_enabled": None, "announcement_uz": None}},
                   headers=sa)
    by_key = {s["key"]: s for s in r.json()}
    assert by_key["announcement_uz"]["value"] == "" and not by_key["announcement_uz"]["overridden"]
    assert client.get("/api/config").json()["announcement"]["uz"] == ""
    assert db_session.scalar(select(AuditLog).where(AuditLog.action == "settings.update"))


def test_settings_are_validated_and_nothing_is_half_saved(client, db_session):
    sa = superadmin(client, db_session)
    cases = [
        ({"secret_key": "x"}, "unknown_setting"),
        ({"secret_key": None}, "unknown_setting"),
        ({"commission_rate": 0.9}, "out_of_range"),
        ({"rate_chat_per_min": 0}, "out_of_range"),
        ({"rate_chat_per_min": 2.5}, "invalid_value"),
        ({"registration_open": "yes"}, "invalid_value"),
        ({"commission_rate": True}, "invalid_value"),
        ({"announcement_uz": "a" * 301}, "too_long"),
    ]
    for values, code in cases:
        r = client.put("/api/superadmin/settings", json={"values": values}, headers=sa)
        assert r.status_code == 400 and r.json()["detail"]["error"] == code, (values, r.text)
    r = client.put("/api/superadmin/settings", json={"values": {"contact_phone": "+998 90 000 00 00",
                                                                "commission_rate": 2}}, headers=sa)
    assert r.status_code == 400
    assert client.get("/api/config").json()["contacts"]["phone"] != "+998 90 000 00 00"


def test_closed_registration_blocks_new_accounts_only(client, db_session):
    existing = make_user(db_session, "old@test.uz", "farmer")
    sa = superadmin(client, db_session)
    client.put("/api/superadmin/settings", json={"values": {"registration_open": False}}, headers=sa)
    assert client.get("/api/config").json()["registration_open"] is False

    code = client.post("/api/auth/otp/request", json={"email": "new@test.uz"}).json()["dev_code"]
    r = client.post("/api/auth/otp/verify", json={"email": "new@test.uz", "code": code,
                                                  "consents": ["external_ai", "terms"]})
    assert r.status_code == 403 and r.json()["detail"]["error"] == "registration_closed"
    login(client, existing.email)  # existing accounts still log in


# ------------------------------------------------------------------ audit, export, system, analytics
def test_staff_actions_are_audited_and_filterable(client, db_session):
    sa = superadmin(client, db_session)
    agro = login(client, make_user(db_session, "agro@test.uz", "agronomist").email)
    crop = db_session.scalar(select(Crop).where(Crop.slug == "melon"))
    assert client.post(f"/api/agronomist/crops/{crop.id}/publish", json={"published": True}, headers=agro).status_code == 200
    client.post("/api/superadmin/system/test-email", json={"to": "me@test.uz"}, headers=sa)

    log = client.get("/api/superadmin/audit", headers=sa).json()
    assert log["total"] >= 2
    actions = [i["action"] for i in log["items"]]
    assert "crop.publish" in actions and "system.test_email" in actions
    only = client.get("/api/superadmin/audit", params={"action": "crop."}, headers=sa).json()
    assert only["total"] == 1 and only["items"][0]["actor"]["role"] == "agronomist"
    assert only["items"][0]["details"]["slug"] == "melon"


def test_csv_export_is_excel_friendly_and_audited(client, db_session):
    sa = superadmin(client, db_session)
    make_user(db_session, "fermer@test.uz", "farmer", name="Ali Валиев")
    r = client.get("/api/superadmin/export/users.csv", headers=sa)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    body = r.content.decode("utf-8")
    assert body.startswith("﻿id,email,phone,name,role")
    assert "fermer@test.uz" in body and "Ali Валиев" in body
    for kind in ("diagnoses", "orders"):
        assert client.get(f"/api/superadmin/export/{kind}.csv", headers=sa).status_code == 200
    assert client.get("/api/superadmin/export/secrets.csv", headers=sa).status_code == 404
    rows = db_session.scalars(select(AuditLog).where(AuditLog.action == "export")).all()
    assert sorted(r.target_type for r in rows) == ["diagnoses", "orders", "users"]


def test_system_status_reports_components_without_secrets(client, db_session):
    sa = superadmin(client, db_session)
    s = client.get("/api/superadmin/system", headers=sa).json()
    assert s["database"]["ok"] is True
    assert s["counts"]["crops_total"] >= 50 and s["counts"]["diseases_total"] >= 200
    assert s["ai"]["engine"] == "mock" and s["email"]["provider"]
    assert "test-secret" not in str(s)  # JWT secret never leaves the server


def test_analytics_series_cover_every_day(client, db_session):
    farmer = login(client, "+998905550003")
    client.post("/api/diagnoses", files=[("images", ("a.jpg", leaf_jpeg(7), "image/jpeg"))], headers=farmer)
    ad = admin(client, db_session)
    a = client.get("/api/admin/analytics", params={"days": 7}, headers=ad).json()
    assert len(a["diagnoses_per_day"]) == 7 and len(a["users_per_day"]) == 7 and len(a["orders_per_day"]) == 7
    assert a["totals"]["diagnoses"] == 1 and a["diagnoses_per_day"][-1]["total"] == 1
    assert a["totals"]["new_users"] >= 2 and sum(a["outcomes"].values()) == 1
    assert client.get("/api/admin/analytics", params={"days": 3}, headers=ad).status_code == 422
