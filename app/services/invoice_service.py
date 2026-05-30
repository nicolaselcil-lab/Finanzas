from decimal import Decimal
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.enums import InvoiceStatus
from app.models.invoice import Invoice, InvoiceLine
from app.schemas.invoice import InvoiceCreate


class InvoiceService:
    def create(self, db: Session, data: InvoiceCreate) -> Invoice:
        if db.query(Invoice).filter(Invoice.invoice_number == data.invoice_number).first():
            raise ValueError(f"Invoice number '{data.invoice_number}' already exists")
        if not data.lines:
            raise ValueError("Invoice must have at least one line item")

        invoice = Invoice(
            invoice_number=data.invoice_number,
            client_name=data.client_name,
            client_email=data.client_email,
            date=data.date,
            due_date=data.due_date,
            notes=data.notes,
            status=InvoiceStatus.DRAFT,
        )
        db.add(invoice)
        db.flush()

        for line_data in data.lines:
            if line_data.quantity <= 0:
                raise ValueError("Line quantity must be positive")
            if line_data.unit_price < 0:
                raise ValueError("Line unit price cannot be negative")
            db.add(InvoiceLine(
                invoice_id=invoice.id,
                description=line_data.description,
                quantity=line_data.quantity,
                unit_price=line_data.unit_price,
                tax_rate=line_data.tax_rate,
            ))

        db.commit()
        db.refresh(invoice)
        return invoice

    def get(self, db: Session, invoice_id: int) -> Optional[Invoice]:
        return db.query(Invoice).filter(Invoice.id == invoice_id).first()

    def list(self, db: Session, status: Optional[InvoiceStatus] = None) -> List[Invoice]:
        query = db.query(Invoice)
        if status:
            query = query.filter(Invoice.status == status)
        return query.order_by(Invoice.date, Invoice.id).all()

    def send(self, db: Session, invoice_id: int) -> Invoice:
        invoice = self._get_or_raise(db, invoice_id)
        if invoice.status != InvoiceStatus.DRAFT:
            raise ValueError("Only DRAFT invoices can be sent")
        invoice.status = InvoiceStatus.SENT
        db.commit()
        db.refresh(invoice)
        return invoice

    def mark_paid(self, db: Session, invoice_id: int) -> Invoice:
        invoice = self._get_or_raise(db, invoice_id)
        if invoice.status not in (InvoiceStatus.DRAFT, InvoiceStatus.SENT):
            raise ValueError("Only DRAFT or SENT invoices can be marked as paid")
        invoice.status = InvoiceStatus.PAID
        db.commit()
        db.refresh(invoice)
        return invoice

    def void(self, db: Session, invoice_id: int) -> Invoice:
        invoice = self._get_or_raise(db, invoice_id)
        if invoice.status == InvoiceStatus.VOID:
            raise ValueError("Invoice is already void")
        invoice.status = InvoiceStatus.VOID
        db.commit()
        db.refresh(invoice)
        return invoice

    def calculate_totals(self, invoice: Invoice) -> Dict[str, float]:
        subtotal = Decimal("0")
        tax_total = Decimal("0")
        for line in invoice.lines:
            line_subtotal = Decimal(str(line.quantity)) * Decimal(str(line.unit_price))
            line_tax = line_subtotal * Decimal(str(line.tax_rate)) / Decimal("100")
            subtotal += line_subtotal
            tax_total += line_tax
        return {
            "subtotal": float(subtotal),
            "tax_total": float(tax_total),
            "total": float(subtotal + tax_total),
        }

    def _get_or_raise(self, db: Session, invoice_id: int) -> Invoice:
        invoice = self.get(db, invoice_id)
        if not invoice:
            raise ValueError(f"Invoice {invoice_id} not found")
        return invoice
