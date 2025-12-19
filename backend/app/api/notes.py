"""
Notes API - Quick notes and documentation endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.note import Note
from app.schemas.note import NoteCreate, NoteUpdate, NoteResponse

router = APIRouter()


@router.get("/", response_model=List[NoteResponse])
async def get_notes(
    project_id: Optional[int] = None,
    search: Optional[str] = None,
    pinned_only: bool = False,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's notes with filters"""
    query = db.query(Note).filter(Note.user_id == current_user.id)

    if pinned_only:
        query = query.filter(Note.is_pinned == True)

    if project_id:
        query = query.filter(Note.project_id == project_id)

    if search:
        # Simple text search (case-insensitive)
        search_pattern = f"%{search}%"
        query = query.filter(
            (Note.title.ilike(search_pattern)) |
            (Note.content.ilike(search_pattern))
        )

    # Order: Pinned first, then by last_edited_at
    query = query.order_by(
        Note.is_pinned.desc(),
        Note.last_edited_at.desc()
    )

    offset = (page - 1) * limit
    notes = query.offset(offset).limit(limit).all()

    return notes


@router.post("/", response_model=NoteResponse, status_code=201)
async def create_note(
    note_data: NoteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create new note"""
    note = Note(
        user_id=current_user.id,
        **note_data.dict()
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.get("/{note_id}", response_model=NoteResponse)
async def get_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific note"""
    note = db.query(Note).filter(
        Note.id == note_id,
        Note.user_id == current_user.id
    ).first()

    if not note:
        raise HTTPException(404, "Note not found")

    return note


@router.patch("/{note_id}", response_model=NoteResponse)
async def update_note(
    note_id: int,
    note_update: NoteUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update note (with autosave support)"""
    note = db.query(Note).filter(
        Note.id == note_id,
        Note.user_id == current_user.id
    ).first()

    if not note:
        raise HTTPException(404, "Note not found")

    update_data = note_update.dict(exclude_unset=True)

    for field, value in update_data.items():
        setattr(note, field, value)

    note.last_edited_at = datetime.utcnow()

    db.commit()
    db.refresh(note)
    return note


@router.post("/{note_id}/toggle-pin", response_model=NoteResponse)
async def toggle_pin(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Toggle note pin status"""
    note = db.query(Note).filter(
        Note.id == note_id,
        Note.user_id == current_user.id
    ).first()

    if not note:
        raise HTTPException(404, "Note not found")

    note.is_pinned = not note.is_pinned
    db.commit()
    db.refresh(note)
    return note


@router.delete("/{note_id}")
async def delete_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete note"""
    note = db.query(Note).filter(
        Note.id == note_id,
        Note.user_id == current_user.id
    ).first()

    if not note:
        raise HTTPException(404, "Note not found")

    db.delete(note)
    db.commit()

    return {"message": "Note deleted successfully"}
