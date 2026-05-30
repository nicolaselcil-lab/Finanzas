import datetime
from sqlalchemy import Column, Integer, String, Date, Numeric, ForeignKey
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.enums import InvoiceStatus


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String, unique=True, nullable=False)
    client_name = Column(String, nullable=False)
    client_email = Column(String, nullable=True)
    date = Column(Date, nullable=False, default=datetime.date.today)
    due_date = Column(Date, nullable=True)
    status = Column(SAEnum(InvoiceStatus), nullable=False, default=InvoiceStatus.DRAFT)
    notes = Column(String, nullable=True)

    lines = relationship("InvoiceLine", back_populates="invoice", cascade="all, delete-orphan")


class InvoiceLine(Base):
    __tablename__ = "invoice_lines"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    description = Column(String, nullable=False)
    quantity = Column(Numeric(precision=10, scale=2), nullable=False)
    unit_price = Column(Numeric(precision=15, scale=2), nullable=False)
    tax_rate = Column(Numeric(precision=5, scale=2), nullable=False, default=0)

    invoice = relationship("Invoice", back_populates="lines")
