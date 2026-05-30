from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import date
from decimal import Decimal
from app.models.enums import InvoiceStatus


class InvoiceLineCreate(BaseModel):
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal = Decimal("0")


class InvoiceLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_id: int
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal


class InvoiceCreate(BaseModel):
    invoice_number: str
    client_name: str
    client_email: Optional[str] = None
    date: date
    due_date: Optional[date] = None
    notes: Optional[str] = None
    lines: List[InvoiceLineCreate]


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_number: str
    client_name: str
    client_email: Optional[str]
    date: date
    due_date: Optional[date]
    status: InvoiceStatus
    notes: Optional[str]
    lines: List[InvoiceLineResponse]
    subtotal: float = 0.0
    tax_total: float = 0.0
    total: float = 0.0
