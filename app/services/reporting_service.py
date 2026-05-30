from decimal import Decimal
from typing import Dict, List

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.enums import AccountType, EntryStatus
from app.models.journal_entry import JournalEntry, JournalLine


class ReportingService:
    def trial_balance(self, db: Session) -> List[Dict]:
        rows = []
        for account in db.query(Account).filter(Account.is_active == True).order_by(Account.code).all():  # noqa: E712
            row = self._account_dr_cr(db, account.id, posted_only=True)
            if row["total_debit"] == 0 and row["total_credit"] == 0:
                continue
            rows.append({
                "account_code": account.code,
                "account_name": account.name,
                "account_type": account.type,
                "debit": row["total_debit"],
                "credit": row["total_credit"],
            })
        return rows

    def balance_sheet(self, db: Session) -> Dict:
        assets = self._balances_by_type(db, AccountType.ASSET)
        liabilities = self._balances_by_type(db, AccountType.LIABILITY)
        equity = self._balances_by_type(db, AccountType.EQUITY)
        return {
            "assets": assets,
            "total_assets": sum(a["balance"] for a in assets),
            "liabilities": liabilities,
            "total_liabilities": sum(l["balance"] for l in liabilities),
            "equity": equity,
            "total_equity": sum(e["balance"] for e in equity),
        }

    def income_statement(self, db: Session) -> Dict:
        revenues = self._balances_by_type(db, AccountType.REVENUE)
        expenses = self._balances_by_type(db, AccountType.EXPENSE)
        total_revenue = sum(r["balance"] for r in revenues)
        total_expenses = sum(e["balance"] for e in expenses)
        return {
            "revenues": revenues,
            "total_revenue": total_revenue,
            "expenses": expenses,
            "total_expenses": total_expenses,
            "net_income": total_revenue - total_expenses,
        }

    def _balances_by_type(self, db: Session, account_type: AccountType) -> List[Dict]:
        accounts = db.query(Account).filter(
            Account.type == account_type,
            Account.is_active == True,  # noqa: E712
        ).order_by(Account.code).all()

        result = []
        for account in accounts:
            row = self._account_dr_cr(db, account.id, posted_only=True)
            total_debit = row["total_debit"]
            total_credit = row["total_credit"]

            if account_type in (AccountType.ASSET, AccountType.EXPENSE):
                balance = total_debit - total_credit
            else:
                balance = total_credit - total_debit

            result.append({
                "account_code": account.code,
                "account_name": account.name,
                "balance": balance,
            })
        return result

    def _account_dr_cr(self, db: Session, account_id: int, posted_only: bool = False) -> Dict:
        query = db.query(
            func.coalesce(func.sum(JournalLine.debit), 0).label("total_debit"),
            func.coalesce(func.sum(JournalLine.credit), 0).label("total_credit"),
        ).filter(JournalLine.account_id == account_id)

        if posted_only:
            query = query.join(JournalEntry).filter(JournalEntry.status == EntryStatus.POSTED)

        row = query.first()
        return {
            "total_debit": float(row.total_debit),
            "total_credit": float(row.total_credit),
        }
