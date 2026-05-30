from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import date
from decimal import Decimal
from app.models.enums import EntryStatus


class JournalLineCreate(BaseModel):
    account_id: int
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    description: Optional[str] = None


class JournalLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entry_id: int
    account_id: int
    debit: Decimal
    credit: Decimal
    description: Optional[str]


class JournalEntryCreate(BaseModel):
    date: date
    description: str
    reference: Optional[str] = None
    lines: List[JournalLineCreate]


class JournalEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date: date
    description: str
    reference: Optional[str]
    status: EntryStatus
    lines: List[JournalLineResponse]
