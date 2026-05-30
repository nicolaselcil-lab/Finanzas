from tests.conftest import make_invoice


TODAY = "2025-03-01"
_PAYLOAD = {
    "invoice_number": "INV-001",
    "client_name": "ACME",
    "date": TODAY,
    "lines": [{"description": "Consulting", "quantity": "5", "unit_price": "200", "tax_rate": "10"}],
}


def test_create_invoice_201(client):
    resp = client.post("/invoices/", json=_PAYLOAD)
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "DRAFT"
    assert data["subtotal"] == 1000.0
    assert data["tax_total"] == 100.0
    assert data["total"] == 1100.0


def test_create_invoice_duplicate_400(client):
    client.post("/invoices/", json=_PAYLOAD)
    resp = client.post("/invoices/", json=_PAYLOAD)
    assert resp.status_code == 400


def test_create_invoice_no_lines_400(client):
    payload = {**_PAYLOAD, "invoice_number": "INV-002", "lines": []}
    resp = client.post("/invoices/", json=payload)
    assert resp.status_code == 400


def test_list_invoices(client, db):
    make_invoice(db, "INV-001")
    make_invoice(db, "INV-002")
    resp = client.get("/invoices/")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_list_invoices_filter_by_status(client, db):
    inv = make_invoice(db, "INV-001")
    make_invoice(db, "INV-002")
    client.post(f"/invoices/{inv.id}/send")
    resp = client.get("/invoices/?status=SENT")
    assert len(resp.json()) == 1


def test_get_invoice_200(client, db):
    inv = make_invoice(db)
    resp = client.get(f"/invoices/{inv.id}")
    assert resp.status_code == 200
    assert resp.json()["invoice_number"] == "INV-001"


def test_get_invoice_404(client):
    resp = client.get("/invoices/9999")
    assert resp.status_code == 404


def test_send_invoice(client, db):
    inv = make_invoice(db)
    resp = client.post(f"/invoices/{inv.id}/send")
    assert resp.status_code == 200
    assert resp.json()["status"] == "SENT"


def test_send_invoice_non_draft_400(client, db):
    inv = make_invoice(db)
    client.post(f"/invoices/{inv.id}/send")
    resp = client.post(f"/invoices/{inv.id}/send")
    assert resp.status_code == 400


def test_pay_invoice(client, db):
    inv = make_invoice(db)
    client.post(f"/invoices/{inv.id}/send")
    resp = client.post(f"/invoices/{inv.id}/pay")
    assert resp.status_code == 200
    assert resp.json()["status"] == "PAID"


def test_void_invoice(client, db):
    inv = make_invoice(db)
    resp = client.post(f"/invoices/{inv.id}/void")
    assert resp.status_code == 200
    assert resp.json()["status"] == "VOID"


def test_void_already_void_400(client, db):
    inv = make_invoice(db)
    client.post(f"/invoices/{inv.id}/void")
    resp = client.post(f"/invoices/{inv.id}/void")
    assert resp.status_code == 400
