from decimal import Decimal
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.enums import EntryStatus
from app.models.journal_entry import JournalEntry, JournalLine
from app.schemas.journal_entry import JournalEntryCreate


class JournalService:
    def create(self, db: Session, data: JournalEntryCreate) -> JournalEntry:
        self._validate(db, data)

        entry = JournalEntry(
            date=data.date,
            description=data.description,
            reference=data.reference,
            status=EntryStatus.DRAFT,
        )
        db.add(entry)
        db.flush()

        for line_data in data.lines:
            db.add(JournalLine(
                entry_id=entry.id,
                account_id=line_data.account_id,
                debit=line_data.debit,
                credit=line_data.credit,
                description=line_data.description,
            ))

        db.commit()
        db.refresh(entry)
        return entry

    def get(self, db: Session, entry_id: int) -> Optional[JournalEntry]:
        return db.query(JournalEntry).filter(JournalEntry.id == entry_id).first()

    def list(self, db: Session) -> List[JournalEntry]:
        return db.query(JournalEntry).order_by(JournalEntry.date, JournalEntry.id).all()

    def post(self, db: Session, entry_id: int) -> JournalEntry:
        entry = self._get_or_raise(db, entry_id)
        if entry.status != EntryStatus.DRAFT:
            raise ValueError("Only DRAFT entries can be posted")
        entry.status = EntryStatus.POSTED
        db.commit()
        db.refresh(entry)
        return entry

    def void(self, db: Session, entry_id: int) -> JournalEntry:
        entry = self._get_or_raise(db, entry_id)
        if entry.status == EntryStatus.VOID:
            raise ValueError("Entry is already void")
        entry.status = EntryStatus.VOID
        db.commit()
        db.refresh(entry)
        return entry

    def _validate(self, db: Session, data: JournalEntryCreate) -> None:
        if not data.lines:
            raise ValueError("Journal entry must have at least one line")

        for line in data.lines:
            if line.debit < 0 or line.credit < 0:
                raise ValueError("Debit and credit amounts cannot be negative")
            if line.debit > 0 and line.credit > 0:
                raise ValueError("A line cannot have both a debit and a credit amount")
            if not db.query(Account).filter(Account.id == line.account_id).first():
                raise ValueError(f"Account {line.account_id} not found")

        total_debit = sum(line.debit for line in data.lines)
        total_credit = sum(line.credit for line in data.lines)

        if total_debit == 0 and total_credit == 0:
            raise ValueError("Journal entry must have non-zero amounts")

        if total_debit != total_credit:
            raise ValueError(
                f"Debits ({total_debit}) must equal credits ({total_credit})"
            )

    def _get_or_raise(self, db: Session, entry_id: int) -> JournalEntry:
        entry = self.get(db, entry_id)
        if not entry:
            raise ValueError(f"Journal entry {entry_id} not found")
        return entry
