from tests.conftest import make_account, make_balanced_entry
from app.models.enums import AccountType


def test_create_account_201(client):
    resp = client.post("/accounts/", json={"code": "1000", "name": "Cash", "type": "ASSET"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["code"] == "1000"
    assert data["is_active"] is True


def test_create_account_duplicate_returns_400(client):
    client.post("/accounts/", json={"code": "1000", "name": "Cash", "type": "ASSET"})
    resp = client.post("/accounts/", json={"code": "1000", "name": "Other", "type": "ASSET"})
    assert resp.status_code == 400


def test_list_accounts_default_active_only(client, db):
    make_account(db, "1000")
    make_account(db, "1001")
    resp = client.get("/accounts/")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_list_accounts_excludes_inactive(client, db):
    from app.schemas.account import AccountUpdate
    from app.services.account_service import AccountService
    a1 = make_account(db, "1000")
    make_account(db, "1001")
    AccountService().update(db, a1.id, AccountUpdate(is_active=False))

    resp = client.get("/accounts/")
    codes = [a["code"] for a in resp.json()]
    assert "1000" not in codes
    assert "1001" in codes


def test_get_account_200(client, db):
    account = make_account(db, "1000")
    resp = client.get(f"/accounts/{account.id}")
    assert resp.status_code == 200
    assert resp.json()["code"] == "1000"


def test_get_account_404(client):
    resp = client.get("/accounts/9999")
    assert resp.status_code == 404


def test_update_account_200(client, db):
    account = make_account(db, "1000")
    resp = client.patch(f"/accounts/{account.id}", json={"name": "Petty Cash"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "Petty Cash"


def test_update_account_404(client):
    resp = client.patch("/accounts/9999", json={"name": "X"})
    assert resp.status_code == 404


def test_get_balance_zero(client, db):
    account = make_account(db, "1000", account_type=AccountType.ASSET)
    resp = client.get(f"/accounts/{account.id}/balance")
    assert resp.status_code == 200
    assert resp.json()["balance"] == 0.0


def test_get_balance_after_entry(client, db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    make_balanced_entry(db, cash.id, rev.id, "750.00")

    resp = client.get(f"/accounts/{cash.id}/balance")
    assert resp.status_code == 200
    assert resp.json()["balance"] == 750.0


def test_get_balance_404(client):
    resp = client.get("/accounts/9999/balance")
    assert resp.status_code == 404
