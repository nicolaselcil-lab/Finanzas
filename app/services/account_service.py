from decimal import Decimal
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.enums import AccountType
from app.models.journal_entry import JournalLine
from app.schemas.account import AccountCreate, AccountUpdate


class AccountService:
    def create(self, db: Session, data: AccountCreate) -> Account:
        if db.query(Account).filter(Account.code == data.code).first():
            raise ValueError(f"Account with code '{data.code}' already exists")
        account = Account(**data.model_dump())
        db.add(account)
        db.commit()
        db.refresh(account)
        return account

    def get(self, db: Session, account_id: int) -> Optional[Account]:
        return db.query(Account).filter(Account.id == account_id).first()

    def get_by_code(self, db: Session, code: str) -> Optional[Account]:
        return db.query(Account).filter(Account.code == code).first()

    def list(self, db: Session, active_only: bool = True) -> List[Account]:
        query = db.query(Account)
        if active_only:
            query = query.filter(Account.is_active == True)  # noqa: E712
        return query.order_by(Account.code).all()

    def update(self, db: Session, account_id: int, data: AccountUpdate) -> Optional[Account]:
        account = self.get(db, account_id)
        if not account:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(account, field, value)
        db.commit()
        db.refresh(account)
        return account

    def get_balance(self, db: Session, account_id: int) -> Decimal:
        account = self.get(db, account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        row = db.query(
            func.coalesce(func.sum(JournalLine.debit), 0).label("total_debit"),
            func.coalesce(func.sum(JournalLine.credit), 0).label("total_credit"),
        ).filter(JournalLine.account_id == account_id).first()

        total_debit = Decimal(str(row.total_debit))
        total_credit = Decimal(str(row.total_credit))

        # Assets and Expenses have a normal debit balance; others have a normal credit balance.
        if account.type in (AccountType.ASSET, AccountType.EXPENSE):
            return total_debit - total_credit
        return total_credit - total_debit
