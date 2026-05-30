from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import InvoiceStatus
from app.schemas.invoice import InvoiceCreate, InvoiceResponse
from app.services.invoice_service import InvoiceService

router = APIRouter()
_service = InvoiceService()


def _to_response(invoice, service) -> dict:
    totals = service.calculate_totals(invoice)
    data = InvoiceResponse.model_validate(invoice).model_dump()
    data.update(totals)
    return data


@router.post("/", status_code=201)
def create_invoice(data: InvoiceCreate, db: Session = Depends(get_db)):
    try:
        invoice = _service.create(db, data)
        return _to_response(invoice, _service)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/")
def list_invoices(status: Optional[InvoiceStatus] = None, db: Session = Depends(get_db)):
    invoices = _service.list(db, status=status)
    return [_to_response(inv, _service) for inv in invoices]


@router.get("/{invoice_id}")
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    invoice = _service.get(db, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return _to_response(invoice, _service)


@router.post("/{invoice_id}/send")
def send_invoice(invoice_id: int, db: Session = Depends(get_db)):
    try:
        invoice = _service.send(db, invoice_id)
        return _to_response(invoice, _service)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{invoice_id}/pay")
def pay_invoice(invoice_id: int, db: Session = Depends(get_db)):
    try:
        invoice = _service.mark_paid(db, invoice_id)
        return _to_response(invoice, _service)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{invoice_id}/void")
def void_invoice(invoice_id: int, db: Session = Depends(get_db)):
    try:
        invoice = _service.void(db, invoice_id)
        return _to_response(invoice, _service)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
