import datetime
from decimal import Decimal

import pytest

from app.models.enums import InvoiceStatus
from app.schemas.invoice import InvoiceCreate, InvoiceLineCreate
from app.services.invoice_service import InvoiceService
from tests.conftest import make_invoice

service = InvoiceService()

TODAY = datetime.date(2025, 3, 1)
DUE = datetime.date(2025, 3, 31)

_LINE = InvoiceLineCreate(description="Consulting", quantity=Decimal("10"), unit_price=Decimal("100"))


def _data(**kwargs):
    return InvoiceCreate(
        invoice_number=kwargs.pop("invoice_number", "INV-001"),
        client_name=kwargs.pop("client_name", "ACME"),
        date=TODAY,
        lines=kwargs.pop("lines", [_LINE]),
        **kwargs,
    )


# --- create ---

def test_create_invoice_defaults_to_draft(db):
    inv = service.create(db, _data())
    assert inv.id is not None
    assert inv.status == InvoiceStatus.DRAFT


def test_create_invoice_stores_fields(db):
    inv = service.create(db, _data(client_email="a@b.com", due_date=DUE, notes="pay on time"))
    assert inv.client_email == "a@b.com"
    assert inv.due_date == DUE
    assert inv.notes == "pay on time"


def test_create_invoice_stores_lines(db):
    lines = [
        InvoiceLineCreate(description="A", quantity=Decimal("1"), unit_price=Decimal("50")),
        InvoiceLineCreate(description="B", quantity=Decimal("2"), unit_price=Decimal("25")),
    ]
    inv = service.create(db, _data(lines=lines))
    assert len(inv.lines) == 2


def test_create_duplicate_number_raises(db):
    service.create(db, _data())
    with pytest.raises(ValueError, match="already exists"):
        service.create(db, _data())


def test_create_no_lines_raises(db):
    with pytest.raises(ValueError, match="at least one"):
        service.create(db, _data(lines=[]))


def test_create_zero_quantity_raises(db):
    bad_line = InvoiceLineCreate(description="X", quantity=Decimal("0"), unit_price=Decimal("10"))
    with pytest.raises(ValueError, match="quantity"):
        service.create(db, _data(lines=[bad_line]))


def test_create_negative_unit_price_raises(db):
    bad_line = InvoiceLineCreate(description="X", quantity=Decimal("1"), unit_price=Decimal("-10"))
    with pytest.raises(ValueError, match="unit price"):
        service.create(db, _data(lines=[bad_line]))


# --- get / list ---

def test_get_existing(db):
    inv = make_invoice(db)
    found = service.get(db, inv.id)
    assert found.id == inv.id


def test_get_nonexistent_returns_none(db):
    assert service.get(db, 9999) is None


def test_list_all(db):
    make_invoice(db, "INV-001")
    make_invoice(db, "INV-002")
    assert len(service.list(db)) == 2


def test_list_filter_by_status(db):
    inv = make_invoice(db, "INV-001")
    make_invoice(db, "INV-002")
    service.send(db, inv.id)
    sent = service.list(db, status=InvoiceStatus.SENT)
    assert len(sent) == 1
    assert sent[0].invoice_number == "INV-001"


# --- status transitions ---

def test_send_draft_invoice(db):
    inv = make_invoice(db)
    sent = service.send(db, inv.id)
    assert sent.status == InvoiceStatus.SENT


def test_send_non_draft_raises(db):
    inv = make_invoice(db)
    service.send(db, inv.id)
    with pytest.raises(ValueError, match="DRAFT"):
        service.send(db, inv.id)


def test_mark_paid_from_draft(db):
    inv = make_invoice(db)
    paid = service.mark_paid(db, inv.id)
    assert paid.status == InvoiceStatus.PAID


def test_mark_paid_from_sent(db):
    inv = make_invoice(db)
    service.send(db, inv.id)
    paid = service.mark_paid(db, inv.id)
    assert paid.status == InvoiceStatus.PAID


def test_mark_paid_from_void_raises(db):
    inv = make_invoice(db)
    service.void(db, inv.id)
    with pytest.raises(ValueError, match="DRAFT or SENT"):
        service.mark_paid(db, inv.id)


def test_void_invoice(db):
    inv = make_invoice(db)
    voided = service.void(db, inv.id)
    assert voided.status == InvoiceStatus.VOID


def test_void_already_void_raises(db):
    inv = make_invoice(db)
    service.void(db, inv.id)
    with pytest.raises(ValueError, match="already void"):
        service.void(db, inv.id)


def test_send_nonexistent_raises(db):
    with pytest.raises(ValueError, match="not found"):
        service.send(db, 9999)


# --- calculate_totals ---

def test_calculate_totals_no_tax(db):
    inv = make_invoice(db)  # 2 units × $50 = $100
    totals = service.calculate_totals(inv)
    assert totals["subtotal"] == pytest.approx(100.0)
    assert totals["tax_total"] == pytest.approx(0.0)
    assert totals["total"] == pytest.approx(100.0)


def test_calculate_totals_with_tax(db):
    line = InvoiceLineCreate(description="X", quantity=Decimal("1"), unit_price=Decimal("200"), tax_rate=Decimal("10"))
    inv = service.create(db, _data(lines=[line]))
    totals = service.calculate_totals(inv)
    assert totals["subtotal"] == pytest.approx(200.0)
    assert totals["tax_total"] == pytest.approx(20.0)
    assert totals["total"] == pytest.approx(220.0)


def test_calculate_totals_multiple_lines(db):
    lines = [
        InvoiceLineCreate(description="A", quantity=Decimal("3"), unit_price=Decimal("100"), tax_rate=Decimal("20")),
        InvoiceLineCreate(description="B", quantity=Decimal("1"), unit_price=Decimal("50"), tax_rate=Decimal("0")),
    ]
    inv = service.create(db, _data(lines=lines))
    totals = service.calculate_totals(inv)
    assert totals["subtotal"] == pytest.approx(350.0)
    assert totals["tax_total"] == pytest.approx(60.0)
    assert totals["total"] == pytest.approx(410.0)
