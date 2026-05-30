from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.account import AccountCreate, AccountResponse, AccountUpdate, AccountWithBalance
from app.services.account_service import AccountService

router = APIRouter()
_service = AccountService()


@router.post("/", response_model=AccountResponse, status_code=201)
def create_account(data: AccountCreate, db: Session = Depends(get_db)):
    try:
        return _service.create(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/", response_model=List[AccountResponse])
def list_accounts(active_only: bool = True, db: Session = Depends(get_db)):
    return _service.list(db, active_only=active_only)


@router.get("/{account_id}", response_model=AccountResponse)
def get_account(account_id: int, db: Session = Depends(get_db)):
    account = _service.get(db, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@router.patch("/{account_id}", response_model=AccountResponse)
def update_account(account_id: int, data: AccountUpdate, db: Session = Depends(get_db)):
    account = _service.update(db, account_id, data)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@router.get("/{account_id}/balance", response_model=AccountWithBalance)
def get_account_balance(account_id: int, db: Session = Depends(get_db)):
    account = _service.get(db, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    balance = _service.get_balance(db, account_id)
    result = AccountWithBalance.model_validate(account)
    result.balance = float(balance)
    return result
