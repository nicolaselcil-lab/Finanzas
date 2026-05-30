import datetime

from tests.conftest import make_account, make_balanced_entry
from app.models.enums import AccountType


TODAY = "2025-01-15"


def _entry_payload(debit_id, credit_id, amount="100.00"):
    return {
        "date": TODAY,
        "description": "Test entry",
        "lines": [
            {"account_id": debit_id, "debit": amount, "credit": "0"},
            {"account_id": credit_id, "debit": "0", "credit": amount},
        ],
    }


def test_create_entry_201(client, db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    resp = client.post("/journal-entries/", json=_entry_payload(cash.id, rev.id))
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "DRAFT"
    assert len(data["lines"]) == 2


def test_create_entry_unbalanced_400(client, db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    payload = {
        "date": TODAY, "description": "Bad",
        "lines": [
            {"account_id": cash.id, "debit": "100", "credit": "0"},
            {"account_id": rev.id, "debit": "0", "credit": "90"},
        ],
    }
    resp = client.post("/journal-entries/", json=payload)
    assert resp.status_code == 400


def test_list_entries(client, db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    make_balanced_entry(db, cash.id, rev.id)
    make_balanced_entry(db, cash.id, rev.id)
    resp = client.get("/journal-entries/")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_get_entry_200(client, db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    resp = client.get(f"/journal-entries/{entry.id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == entry.id


def test_get_entry_404(client):
    resp = client.get("/journal-entries/9999")
    assert resp.status_code == 404


def test_post_entry(client, db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    resp = client.post(f"/journal-entries/{entry.id}/post")
    assert resp.status_code == 200
    assert resp.json()["status"] == "POSTED"


def test_post_entry_twice_400(client, db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    client.post(f"/journal-entries/{entry.id}/post")
    resp = client.post(f"/journal-entries/{entry.id}/post")
    assert resp.status_code == 400


def test_void_entry(client, db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    resp = client.post(f"/journal-entries/{entry.id}/void")
    assert resp.status_code == 200
    assert resp.json()["status"] == "VOID"


def test_void_entry_twice_400(client, db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    client.post(f"/journal-entries/{entry.id}/void")
    resp = client.post(f"/journal-entries/{entry.id}/void")
    assert resp.status_code == 400
