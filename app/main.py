from fastapi import FastAPI

from app.database import Base, engine
from app.routers import accounts, invoices, journal_entries, reports

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Finanzas", description="Accounting & Bookkeeping API", version="0.1.0")

app.include_router(accounts.router, prefix="/accounts", tags=["accounts"])
app.include_router(journal_entries.router, prefix="/journal-entries", tags=["journal-entries"])
app.include_router(invoices.router, prefix="/invoices", tags=["invoices"])
app.include_router(reports.router, prefix="/reports", tags=["reports"])
