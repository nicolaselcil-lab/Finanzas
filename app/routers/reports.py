from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.reporting_service import ReportingService

router = APIRouter()
_service = ReportingService()


@router.get("/trial-balance")
def trial_balance(db: Session = Depends(get_db)):
    return _service.trial_balance(db)


@router.get("/balance-sheet")
def balance_sheet(db: Session = Depends(get_db)):
    return _service.balance_sheet(db)


@router.get("/income-statement")
def income_statement(db: Session = Depends(get_db)):
    return _service.income_statement(db)
