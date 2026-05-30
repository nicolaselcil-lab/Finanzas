import pytest
from app.models.enums import AccountType, EntryStatus
from app.services.reporting_service import ReportingService
from app.services.journal_service import JournalService
from tests.conftest import make_account, make_balanced_entry

service = ReportingService()
journal_svc = JournalService()


def _post(db, entry):
    journal_svc.post(db, entry.id)
    return entry


# --- trial balance ---

def test_trial_balance_empty(db):
    assert service.trial_balance(db) == []


def test_trial_balance_excludes_accounts_with_no_movements(db):
    make_account(db, "1000", account_type=AccountType.ASSET)
    assert service.trial_balance(db) == []


def test_trial_balance_excludes_draft_entries(db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    make_balanced_entry(db, cash.id, rev.id, "500.00")  # draft, not posted

    assert service.trial_balance(db) == []


def test_trial_balance_includes_posted_entries(db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    _post(db, make_balanced_entry(db, cash.id, rev.id, "300.00"))

    rows = service.trial_balance(db)
    assert len(rows) == 2
    codes = {r["account_code"] for r in rows}
    assert codes == {"1000", "4000"}


def test_trial_balance_debits_equal_credits(db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    _post(db, make_balanced_entry(db, cash.id, rev.id, "300.00"))

    rows = service.trial_balance(db)
    total_debit = sum(r["debit"] for r in rows)
    total_credit = sum(r["credit"] for r in rows)
    assert total_debit == pytest.approx(total_credit)


# --- balance sheet ---

def test_balance_sheet_empty(db):
    result = service.balance_sheet(db)
    assert result["total_assets"] == 0
    assert result["total_liabilities"] == 0
    assert result["total_equity"] == 0


def test_balance_sheet_reflects_posted_entries(db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    equity = make_account(db, "3000", name="Owner equity", account_type=AccountType.EQUITY)
    _post(db, make_balanced_entry(db, cash.id, equity.id, "5000.00"))

    result = service.balance_sheet(db)
    assert result["total_assets"] == pytest.approx(5000.0)
    assert result["total_equity"] == pytest.approx(5000.0)


def test_balance_sheet_accounting_equation(db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    loan = make_account(db, "2000", name="Loan payable", account_type=AccountType.LIABILITY)
    equity = make_account(db, "3000", name="Owner equity", account_type=AccountType.EQUITY)

    _post(db, make_balanced_entry(db, cash.id, loan.id, "3000.00"))
    _post(db, make_balanced_entry(db, cash.id, equity.id, "2000.00"))

    result = service.balance_sheet(db)
    assert result["total_assets"] == pytest.approx(result["total_liabilities"] + result["total_equity"])


# --- income statement ---

def test_income_statement_empty(db):
    result = service.income_statement(db)
    assert result["total_revenue"] == 0
    assert result["total_expenses"] == 0
    assert result["net_income"] == 0


def test_income_statement_net_income(db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    exp = make_account(db, "5000", name="Rent", account_type=AccountType.EXPENSE)

    _post(db, make_balanced_entry(db, cash.id, rev.id, "1000.00"))   # revenue
    _post(db, make_balanced_entry(db, exp.id, cash.id, "300.00"))    # expense

    result = service.income_statement(db)
    assert result["total_revenue"] == pytest.approx(1000.0)
    assert result["total_expenses"] == pytest.approx(300.0)
    assert result["net_income"] == pytest.approx(700.0)


def test_income_statement_net_loss(db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    exp = make_account(db, "5000", name="Expenses", account_type=AccountType.EXPENSE)

    _post(db, make_balanced_entry(db, cash.id, rev.id, "100.00"))
    _post(db, make_balanced_entry(db, exp.id, cash.id, "400.00"))

    result = service.income_statement(db)
    assert result["net_income"] == pytest.approx(-300.0)


def test_income_statement_excludes_draft_entries(db):
    cash = make_account(db, "1000", account_type=AccountType.ASSET)
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    make_balanced_entry(db, cash.id, rev.id, "500.00")  # draft only

    result = service.income_statement(db)
    assert result["total_revenue"] == 0
