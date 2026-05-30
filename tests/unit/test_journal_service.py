import datetime
from decimal import Decimal

import pytest

from app.models.enums import AccountType, EntryStatus
from app.schemas.journal_entry import JournalEntryCreate, JournalLineCreate
from app.services.journal_service import JournalService
from tests.conftest import make_account, make_balanced_entry

service = JournalService()

TODAY = datetime.date(2025, 1, 15)


def _entry_data(debit_id, credit_id, amount="100.00", **kwargs):
    return JournalEntryCreate(
        date=TODAY,
        description="Test",
        lines=[
            JournalLineCreate(account_id=debit_id, debit=Decimal(amount)),
            JournalLineCreate(account_id=credit_id, credit=Decimal(amount)),
        ],
        **kwargs,
    )


# --- create ---

def test_create_entry_returns_draft(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = service.create(db, _entry_data(cash.id, rev.id))
    assert entry.id is not None
    assert entry.status == EntryStatus.DRAFT
    assert len(entry.lines) == 2


def test_create_entry_stores_reference(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = service.create(db, _entry_data(cash.id, rev.id, reference="REF-99"))
    assert entry.reference == "REF-99"


def test_create_entry_with_optional_line_description(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    data = JournalEntryCreate(
        date=TODAY, description="Sale",
        lines=[
            JournalLineCreate(account_id=cash.id, debit=Decimal("50"), description="cash recv"),
            JournalLineCreate(account_id=rev.id, credit=Decimal("50")),
        ],
    )
    entry = service.create(db, data)
    line_descs = {l.account_id: l.description for l in entry.lines}
    assert line_descs[cash.id] == "cash recv"


def test_create_raises_if_unbalanced(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    data = JournalEntryCreate(
        date=TODAY, description="Bad",
        lines=[
            JournalLineCreate(account_id=cash.id, debit=Decimal("100")),
            JournalLineCreate(account_id=rev.id, credit=Decimal("90")),
        ],
    )
    with pytest.raises(ValueError, match="must equal"):
        service.create(db, data)


def test_create_raises_if_no_lines(db):
    with pytest.raises(ValueError, match="at least one line"):
        service.create(db, JournalEntryCreate(date=TODAY, description="Empty", lines=[]))


def test_create_raises_if_zero_amounts(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    data = JournalEntryCreate(
        date=TODAY, description="Zero",
        lines=[
            JournalLineCreate(account_id=cash.id, debit=Decimal("0")),
            JournalLineCreate(account_id=rev.id, credit=Decimal("0")),
        ],
    )
    with pytest.raises(ValueError, match="non-zero"):
        service.create(db, data)


def test_create_raises_if_negative_amount(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    data = JournalEntryCreate(
        date=TODAY, description="Negative",
        lines=[
            JournalLineCreate(account_id=cash.id, debit=Decimal("-50")),
            JournalLineCreate(account_id=rev.id, credit=Decimal("-50")),
        ],
    )
    with pytest.raises(ValueError, match="negative"):
        service.create(db, data)


def test_create_raises_if_line_has_both_debit_and_credit(db):
    cash = make_account(db, "1000")
    data = JournalEntryCreate(
        date=TODAY, description="Bad line",
        lines=[JournalLineCreate(account_id=cash.id, debit=Decimal("50"), credit=Decimal("50"))],
    )
    with pytest.raises(ValueError, match="both"):
        service.create(db, data)


def test_create_raises_if_account_not_found(db):
    cash = make_account(db, "1000")
    data = JournalEntryCreate(
        date=TODAY, description="Missing acct",
        lines=[
            JournalLineCreate(account_id=cash.id, debit=Decimal("100")),
            JournalLineCreate(account_id=9999, credit=Decimal("100")),
        ],
    )
    with pytest.raises(ValueError, match="not found"):
        service.create(db, data)


# --- get / list ---

def test_get_existing_entry(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    found = service.get(db, entry.id)
    assert found is not None
    assert found.id == entry.id


def test_get_nonexistent_returns_none(db):
    assert service.get(db, 9999) is None


def test_list_returns_all_entries(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    make_balanced_entry(db, cash.id, rev.id)
    make_balanced_entry(db, cash.id, rev.id)
    assert len(service.list(db)) == 2


# --- post ---

def test_post_draft_entry(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    posted = service.post(db, entry.id)
    assert posted.status == EntryStatus.POSTED


def test_post_already_posted_raises(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    service.post(db, entry.id)
    with pytest.raises(ValueError, match="DRAFT"):
        service.post(db, entry.id)


def test_post_nonexistent_raises(db):
    with pytest.raises(ValueError, match="not found"):
        service.post(db, 9999)


# --- void ---

def test_void_draft_entry(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    voided = service.void(db, entry.id)
    assert voided.status == EntryStatus.VOID


def test_void_posted_entry(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    service.post(db, entry.id)
    voided = service.void(db, entry.id)
    assert voided.status == EntryStatus.VOID


def test_void_already_void_raises(db):
    cash = make_account(db, "1000")
    rev = make_account(db, "4000", account_type=AccountType.REVENUE)
    entry = make_balanced_entry(db, cash.id, rev.id)
    service.void(db, entry.id)
    with pytest.raises(ValueError, match="already void"):
        service.void(db, entry.id)


def test_void_nonexistent_raises(db):
    with pytest.raises(ValueError, match="not found"):
        service.void(db, 9999)
