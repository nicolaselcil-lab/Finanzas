import datetime
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app
from app.models.enums import AccountType
from app.schemas.account import AccountCreate
from app.schemas.journal_entry import JournalEntryCreate, JournalLineCreate
from app.schemas.invoice import InvoiceCreate, InvoiceLineCreate
from app.services.account_service import AccountService
from app.services.invoice_service import InvoiceService
from app.services.journal_service import JournalService


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Shared helpers that build common test objects
# ---------------------------------------------------------------------------

def make_account(db, code="1000", name="Cash", account_type=AccountType.ASSET, parent_id=None):
    return AccountService().create(db, AccountCreate(
        code=code, name=name, type=account_type, parent_id=parent_id,
    ))


def make_balanced_entry(db, debit_account_id, credit_account_id, amount="100.00"):
    from decimal import Decimal
    return JournalService().create(db, JournalEntryCreate(
        date=datetime.date(2025, 1, 1),
        description="Test entry",
        lines=[
            JournalLineCreate(account_id=debit_account_id, debit=Decimal(amount)),
            JournalLineCreate(account_id=credit_account_id, credit=Decimal(amount)),
        ],
    ))


def make_invoice(db, invoice_number="INV-001", client="ACME"):
    from decimal import Decimal
    return InvoiceService().create(db, InvoiceCreate(
        invoice_number=invoice_number,
        client_name=client,
        date=datetime.date(2025, 1, 1),
        lines=[InvoiceLineCreate(description="Service", quantity=Decimal("2"), unit_price=Decimal("50"))],
    ))
