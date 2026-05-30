import pytest
from decimal import Decimal

from app.models.enums import AccountType
from app.schemas.account import AccountCreate, AccountUpdate
from app.services.account_service import AccountService
from tests.conftest import make_account, make_balanced_entry

service = AccountService()


def test_create_account(db):
    account = service.create(db, AccountCreate(code="1000", name="Cash", type=AccountType.ASSET))
    assert account.id is not None
    assert account.code == "1000"
    assert account.name == "Cash"
    assert account.type == AccountType.ASSET
    assert account.is_active is True


def test_create_account_duplicate_code_raises(db):
    service.create(db, AccountCreate(code="1000", name="Cash", type=AccountType.ASSET))
    with pytest.raises(ValueError, match="already exists"):
        service.create(db, AccountCreate(code="1000", name="Other", type=AccountType.ASSET))


def test_create_account_with_parent(db):
    parent = make_account(db, code="1000", name="Assets")
    child = service.create(db, AccountCreate(code="1001", name="Cash", type=AccountType.ASSET, parent_id=parent.id))
    assert child.parent_id == parent.id


def test_get_existing_account(db):
    created = make_account(db)
    found = service.get(db, created.id)
    assert found is not None
    assert found.id == created.id


def test_get_nonexistent_account_returns_none(db):
    assert service.get(db, 9999) is None


def test_get_by_code(db):
    make_account(db, code="1000")
    found = service.get_by_code(db, "1000")
    assert found is not None
    assert found.code == "1000"


def test_get_by_code_missing_returns_none(db):
    assert service.get_by_code(db, "NOPE") is None


def test_list_returns_only_active_by_default(db):
    make_account(db, code="1000")
    inactive = make_account(db, code="1001")
    service.update(db, inactive.id, AccountUpdate(is_active=False))

    active = service.list(db)
    codes = [a.code for a in active]
    assert "1000" in codes
    assert "1001" not in codes


def test_list_all_includes_inactive(db):
    make_account(db, code="1000")
    inactive = make_account(db, code="1001")
    service.update(db, inactive.id, AccountUpdate(is_active=False))

    all_accounts = service.list(db, active_only=False)
    assert len(all_accounts) == 2


def test_list_ordered_by_code(db):
    make_account(db, code="2000")
    make_account(db, code="1000")
    codes = [a.code for a in service.list(db)]
    assert codes == sorted(codes)


def test_update_name(db):
    account = make_account(db, code="1000")
    updated = service.update(db, account.id, AccountUpdate(name="Petty Cash"))
    assert updated.name == "Petty Cash"


def test_update_deactivate(db):
    account = make_account(db, code="1000")
    updated = service.update(db, account.id, AccountUpdate(is_active=False))
    assert updated.is_active is False


def test_update_nonexistent_returns_none(db):
    assert service.update(db, 9999, AccountUpdate(name="X")) is None


def test_get_balance_zero_no_transactions(db):
    account = make_account(db, code="1000", account_type=AccountType.ASSET)
    assert service.get_balance(db, account.id) == Decimal("0")


def test_get_balance_asset_debit_increases(db):
    cash = make_account(db, code="1000", account_type=AccountType.ASSET)
    revenue = make_account(db, code="4000", account_type=AccountType.REVENUE)
    make_balanced_entry(db, cash.id, revenue.id, "250.00")

    assert service.get_balance(db, cash.id) == Decimal("250.00")


def test_get_balance_liability_credit_increases(db):
    cash = make_account(db, code="1000", account_type=AccountType.ASSET)
    loan = make_account(db, code="2000", name="Loan", account_type=AccountType.LIABILITY)
    make_balanced_entry(db, cash.id, loan.id, "1000.00")

    assert service.get_balance(db, loan.id) == Decimal("1000.00")


def test_get_balance_expense_debit_increases(db):
    expense = make_account(db, code="5000", name="Rent", account_type=AccountType.EXPENSE)
    cash = make_account(db, code="1000", account_type=AccountType.ASSET)
    make_balanced_entry(db, expense.id, cash.id, "500.00")

    assert service.get_balance(db, expense.id) == Decimal("500.00")


def test_get_balance_nonexistent_raises(db):
    with pytest.raises(ValueError, match="not found"):
        service.get_balance(db, 9999)
