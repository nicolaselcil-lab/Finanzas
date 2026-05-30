from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.journal_entry import JournalEntryCreate, JournalEntryResponse
from app.services.journal_service import JournalService

router = APIRouter()
_service = JournalService()


@router.post("/", response_model=JournalEntryResponse, status_code=201)
def create_entry(data: JournalEntryCreate, db: Session = Depends(get_db)):
    try:
        return _service.create(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/", response_model=List[JournalEntryResponse])
def list_entries(db: Session = Depends(get_db)):
    return _service.list(db)


@router.get("/{entry_id}", response_model=JournalEntryResponse)
def get_entry(entry_id: int, db: Session = Depends(get_db)):
    entry = _service.get(db, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    return entry


@router.post("/{entry_id}/post", response_model=JournalEntryResponse)
def post_entry(entry_id: int, db: Session = Depends(get_db)):
    try:
        return _service.post(db, entry_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{entry_id}/void", response_model=JournalEntryResponse)
def void_entry(entry_id: int, db: Session = Depends(get_db)):
    try:
        return _service.void(db, entry_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
