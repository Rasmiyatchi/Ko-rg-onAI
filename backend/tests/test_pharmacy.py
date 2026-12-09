"""MVP-2 (TZ 7) incl. the mandatory tests of TZ 9:
- an unverified pharmacy cannot accept orders and is not listed
- a product without registry_no never enters the catalog
"""

from datetime import date, timedelta

from sqlalchemy import select

from app.db import utcnow
from app.models import Disease, Order, OrderEvent, Pharmacy, Product, Treatment, TreatmentProduct
from app.models.catalog import TREATMENT_APPROVED
from app.services.pharmacy import auto_reject_expired
from tests.conftest import login, make_user


def setup_market(client, db, verify=True):
    admin_u = make_user(db, "+998903000001", "admin")
    admin = login(client, admin_u.email)
    owner = login(client, "+998903000002")
    p = client.post("/api/admin/products", json={"name": "Fungitsid T", "registry_no": "UZ-0001",
                                                 "active_substance": "S", "category": "fungicide"}, headers=admin).json()
    q = client.post("/api/admin/products", json={"name": "Analog T2", "registry_no": "UZ-0002",
                                                 "active_substance": "S", "category": "fungicide"}, headers=admin).json()
    r = client.post(
        "/api/pharmacies/apply",
        data={"name": "Agro 1", "stir": "123456789", "address": "Qibray 1", "district": "qibray",
              "phone": "901234567", "work_hours": "8-18", "license_no": "L-1",
              "license_valid_until": (date.today() + timedelta(days=100)).isoformat(), "delivery_mode": "self",
              "doc_codes": ["license"]},
        files=[("files", ("lic.pdf", b"%PDF-1.4 test", "application/pdf"))],
        headers=owner,
    )
    assert r.status_code == 201, r.text
    ph = r.json()
    assert ph["status"] == "pending"
    client.put("/api/pharmacy/stock", json=[{"product_id": p["id"], "price_uzs": 100_000, "qty": 10}], headers=owner)
    client.put("/api/pharmacy/zones", json=[{"district": "qibray", "fee_uzs": 10_000, "min_order_uzs": 50_000,
                                             "eta_hours": 24}], headers=owner)
    if verify:
        assert client.post(f"/api/admin/pharmacies/{ph['id']}/verify", json={}, headers=admin).status_code == 200
    farmer = login(client, "+998903000003")
    return admin, owner, farmer, ph, p, q


def order(client, farmer, ph, p, qty=2, **kw):
    body = {"pharmacy_id": ph["id"], "items": [{"product_id": p["id"], "qty": qty}], "district": "qibray",
            "address": "Qibray, 5-uy", "fulfillment": "delivery", "phone": "90 765 43 21"} | kw
    return client.post("/api/orders", json=body, headers=farmer)


def test_product_without_registry_no_is_rejected(client, db_session):
    admin, owner, *_ = setup_market(client, db_session)
    r = client.post("/api/admin/products", json={"name": "No reg", "registry_no": ""}, headers=admin)
    assert r.status_code in (400, 422)
    csv_data = "name,registry_no,price,qty\nYangi dori,UZ-9,5000,3\nRo'yxatsiz,,4000,1\n"
    r = client.post("/api/pharmacy/stock/import", files={"file": ("s.csv", csv_data.encode(), "text/csv")}, headers=owner)
    body = r.json()
    assert body["rows_updated"] == 1 and body["products_created"] == 1
    assert body["errors"] == [{"row": 3, "error": "registry_no_required"}]
    assert db_session.scalar(select(Product).where(Product.name == "Ro'yxatsiz")) is None


def test_unverified_pharmacy_is_hidden_and_cannot_take_orders(client, db_session):
    admin, owner, farmer, ph, p, _ = setup_market(client, db_session, verify=False)
    assert client.get("/api/pharmacies").json() == []
    assert client.get(f"/api/products/{p['id']}/offers", params={"district": "qibray"}).json() == []
    r = order(client, farmer, ph, p)
    assert r.status_code == 409 and r.json()["detail"]["error"] == "pharmacy_unavailable"
    # verified -> order -> suspended -> cannot accept
    client.post(f"/api/admin/pharmacies/{ph['id']}/verify", json={}, headers=admin)
    o = order(client, farmer, ph, p).json()
    client.post(f"/api/admin/pharmacies/{ph['id']}/suspend", json={"note": "test"}, headers=admin)
    r = client.post(f"/api/pharmacy/orders/{o['id']}/accept", headers=owner)
    assert r.status_code == 409 and r.json()["detail"]["error"] == "pharmacy_not_verified"


def test_full_cod_flow_events_stock_commission_review_payout(client, db_session):
    admin, owner, farmer, ph, p, _ = setup_market(client, db_session)
    offers = client.get(f"/api/products/{p['id']}/offers", params={"district": "qibray"}).json()
    assert offers[0]["price_uzs"] == 100_000 and offers[0]["delivery_fee_uzs"] == 10_000
    o = order(client, farmer, ph, p).json()
    assert o["status"] == "created" and o["subtotal_uzs"] == 200_000
    assert o["platform_fee_uzs"] == 10_000  # COMMISSION_RATE=0.05 in tests
    assert o["pharmacy_payout_uzs"] == 200_000 - 10_000 + 10_000
    assert o["items"][0]["registry_no"] == "UZ-0001"

    # farmer cannot move pharmacy states, pharmacy cannot confirm delivery
    assert client.post(f"/api/orders/{o['id']}/confirm-delivery", headers=farmer).status_code == 409
    for step in ("accept",):
        assert client.post(f"/api/pharmacy/orders/{o['id']}/{step}", headers=owner).status_code == 200
    stock = client.get("/api/pharmacy/stock", headers=owner).json()
    assert stock[0]["qty"] == 8  # reserved on accept
    for st in ("preparing", "shipped"):
        assert client.post(f"/api/pharmacy/orders/{o['id']}/status", json={"status": st}, headers=owner).status_code == 200
    assert client.post(f"/api/orders/{o['id']}/confirm-delivery", headers=farmer).status_code == 200
    assert client.post(f"/api/pharmacy/orders/{o['id']}/status", json={"status": "paid_cash"}, headers=owner).status_code == 200
    assert client.post(f"/api/orders/{o['id']}/review", json={"rating": 4, "comment": "yaxshi"}, headers=farmer).status_code == 200

    events = [e.status for e in db_session.scalars(select(OrderEvent).where(OrderEvent.order_id == o["id"]).order_by(OrderEvent.id))]
    assert events == ["created", "accepted", "preparing", "shipped", "delivered", "paid_cash"]
    assert client.get("/api/pharmacies").json()[0]["rating_avg"] == 4.0

    today = date.today()
    rep = client.get("/api/pharmacy/reports", params={"from": (today - timedelta(days=7)).isoformat(),
                                                      "to": today.isoformat()}, headers=owner).json()
    assert rep["summary"]["orders_count"] == 1 and rep["summary"]["platform_fee_uzs"] == 10_000
    payouts = client.post("/api/admin/payouts/generate", json={"period_from": (today - timedelta(days=7)).isoformat(),
                                                               "period_to": today.isoformat()}, headers=admin).json()
    assert payouts[0]["gross_uzs"] == 210_000 and payouts[0]["amount_uzs"] == 200_000
    assert client.post("/api/admin/payouts/generate", json={"period_from": (today - timedelta(days=7)).isoformat(),
                                                            "period_to": today.isoformat()}, headers=admin).json() == []


def test_delivery_rules(client, db_session):
    _, _, farmer, ph, p, _ = setup_market(client, db_session)
    assert order(client, farmer, ph, p, district="chinoz").json()["detail"]["error"] == "district_not_served"
    assert order(client, farmer, ph, p, qty=50).json()["detail"]["error"] == "insufficient_stock"
    r = order(client, farmer, ph, p, qty=1, fulfillment="delivery").json()  # 100k >= 50k min
    assert r["status"] == "created"
    assert order(client, farmer, ph, p, payment_method="click").json()["detail"]["error"] == "payment_method_unavailable"
    pickup = order(client, farmer, ph, p, qty=1, fulfillment="pickup", district="chinoz", address=None).json()
    assert pickup["delivery_fee_uzs"] == 0


def test_auto_reject_after_timeout_offers_alternatives(client, db_session):
    _, owner, farmer, ph, p, _ = setup_market(client, db_session)
    o = order(client, farmer, ph, p).json()
    row = db_session.get(Order, o["id"])
    row.accept_deadline = utcnow() - timedelta(minutes=1)
    db_session.commit()
    assert auto_reject_expired(db_session) == [o["id"]]
    body = client.get(f"/api/orders/{o['id']}", headers=farmer).json()
    assert body["status"] == "rejected_by_pharmacy" and body["events"][-1]["note"] == "auto_timeout"
    alts = client.get(f"/api/orders/{o['id']}/alternatives", headers=farmer).json()
    assert alts[0]["offers"] == []  # only one pharmacy in this test


def test_dispute_flow(client, db_session):
    admin, owner, farmer, ph, p, _ = setup_market(client, db_session)
    o = order(client, farmer, ph, p).json()
    client.post(f"/api/pharmacy/orders/{o['id']}/accept", headers=owner)
    for st in ("preparing", "shipped"):
        client.post(f"/api/pharmacy/orders/{o['id']}/status", json={"status": st}, headers=owner)
    client.post(f"/api/orders/{o['id']}/confirm-delivery", headers=farmer)
    r = client.post(f"/api/orders/{o['id']}/dispute", json={"reason": "no_label", "description": "yorliq yo'q"}, headers=farmer)
    assert r.json()["status"] == "dispute"
    disputes = client.get("/api/admin/disputes", headers=admin).json()
    assert disputes[0]["reason"] == "no_label"
    r = client.post(f"/api/admin/disputes/{disputes[0]['id']}/resolve", json={"resolution": "refunded", "note": "pul qaytarildi"}, headers=admin)
    assert r.status_code == 200
    assert client.get(f"/api/orders/{o['id']}", headers=farmer).json()["status"] == "refunded"


def test_pharmacy_sees_only_own_orders(client, db_session):
    _, owner, farmer, ph, p, _ = setup_market(client, db_session)
    o = order(client, farmer, ph, p).json()
    other = login(client, "+998903000099")
    assert client.post(f"/api/pharmacy/orders/{o['id']}/accept", headers=other).status_code == 404
    assert client.get(f"/api/orders/{o['id']}", headers=other).status_code == 404


def test_expired_license_suspends(client, db_session):
    _, _, _, ph, p, _ = setup_market(client, db_session)
    row = db_session.get(Pharmacy, ph["id"])
    row.license_valid_until = date.today() - timedelta(days=1)
    db_session.commit()
    assert client.get("/api/pharmacies").json() == []
    db_session.refresh(row)
    assert row.status == "suspended"


def test_treatment_offers_and_approved_analogs(client, db_session):
    admin, owner, farmer, ph, p, q = setup_market(client, db_session)
    d = db_session.scalar(select(Disease).where(Disease.slug == "tomato-late-blight"))
    draft = Treatment(disease_id=d.id, method="chemical", title_uz="T", product_name="Analog T2", registry_no="UZ-0002",
                      dosage="x", status="draft")
    db_session.add(draft)
    db_session.flush()
    db_session.add(TreatmentProduct(treatment_id=draft.id, product_id=q["id"]))
    db_session.commit()
    assert client.get(f"/api/treatments/{draft.id}/offers", params={"district": "qibray"}).status_code == 404
    draft.status = TREATMENT_APPROVED
    db_session.commit()
    # Analog T2 is not stocked; Fungitsid T is, but analog relation is not approved yet
    assert client.get(f"/api/treatments/{draft.id}/offers", params={"district": "qibray"}).json() == []
    agro_u = make_user(db_session, "+998903000050", "agronomist")
    agro = login(client, agro_u.email)
    client.post("/api/agronomist/analogs", json={"product_id": q["id"], "analog_product_id": p["id"]}, headers=agro)
    res = client.get(f"/api/treatments/{draft.id}/offers", params={"district": "qibray"}).json()
    assert res[0]["is_analog"] is True and res[0]["product"]["registry_no"] == "UZ-0001"


def test_order_needs_a_contact_phone(client, db_session):
    """E-mail accounts may have no phone; the pharmacy needs one to deliver."""
    _, _, farmer, ph, p, _ = setup_market(client, db_session)
    r = order(client, farmer, ph, p, phone=None)
    assert r.status_code == 400 and r.json()["detail"]["error"] == "phone_required"
    client.put("/api/me", json={"phone": "901112233"}, headers=farmer)
    r = order(client, farmer, ph, p, phone=None)
    assert r.status_code == 201 and r.json()["phone"] == "+998901112233"  # falls back to the profile phone
