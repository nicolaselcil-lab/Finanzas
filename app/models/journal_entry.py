import datetime
from sqlalchemy import Column, Integer, String, Date, Numeric, ForeignKey
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.enums import EntryStatus


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, default=datetime.date.today)
    description = Column(String, nullable=False)
    reference = Column(String, nullable=True)
    status = Column(SAEnum(EntryStatus), nullable=False, default=EntryStatus.DRAFT)

    lines = relationship("JournalLine", back_populates="entry", cascade="all, delete-orphan")


class JournalLine(Base):
    __tablename__ = "journal_lines"

    id = Column(Integer, primary_key=True, index=True)
    entry_id = Column(Integer, ForeignKey("journal_entries.id"), nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    debit = Column(Numeric(precision=15, scale=2), nullable=False, default=0)
    credit = Column(Numeric(precision=15, scale=2), nullable=False, default=0)
    description = Column(String, nullable=True)

    entry = relationship("JournalEntry", back_populates="lines")
    account = relationship("Account", back_populates="journal_lines")
