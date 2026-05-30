from app.models.enums import AccountType
from app.services.journal_service import JournalService
from tests.conftest import make_account, make_balanced_entry

journal_svc = JournalService()


def _post(db, entry):
    journal_svc.post(db, entry.id)
    return entry


def test_trial_balance_empty(client):
    resp = client.get("/reports/trial-balance")
    assert resp.status_code == 200
    assert resp.json() == []


def test_trial_balance_with_data(client, db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    _post(db, make_balanced_entry(db, cash.id, rev.id, "400.00"))

    resp = client.get("/reports/trial-balance")
    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 2
    total_debit = sum(r["debit"] for r in rows)
    total_credit = sum(r["credit"] for r in rows)
    assert total_debit == total_credit


def test_balance_sheet_empty(client):
    resp = client.get("/reports/balance-sheet")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_assets"] == 0
    assert data["total_liabilities"] == 0
    assert data["total_equity"] == 0


def test_balance_sheet_with_data(client, db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    equity = make_account(db, "3000", name="Owner equity", account_type=AccountType.EQUITY)
    _post(db, make_balanced_entry(db, cash.id, equity.id, "10000.00"))

    resp = client.get("/reports/balance-sheet")
    data = resp.json()
    assert data["total_assets"] == 10000.0
    assert data["total_equity"] == 10000.0
    assert data["total_assets"] == data["total_liabilities"] + data["total_equity"]


def test_income_statement_empty(client):
    resp = client.get("/reports/income-statement")
    assert resp.status_code == 200
    data = resp.json()
    assert data["net_income"] == 0


def test_income_statement_with_data(client, db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    exp = make_account(db, "5000", name="Rent", account_type=AccountType.EXPENSE)

    _post(db, make_balanced_entry(db, cash.id, rev.id, "2000.00"))
    _post(db, make_balanced_entry(db, exp.id, cash.id, "500.00"))

    resp = client.get("/reports/income-statement")
    data = resp.json()
    assert data["total_revenue"] == 2000.0
    assert data["total_expenses"] == 500.0
    assert data["net_income"] == 1500.0
