"""
Time Entries API - Time tracking sync and management
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.time_entry import TimeEntry
from app.models.subscription import Subscription
from app.schemas.time_entry import (
    TimeEntryCreate,
    TimeEntryUpdate,
    TimeEntryResponse,
    TimeEntrySyncRequest,
    TimeEntrySyncResponse
)

router = APIRouter()


@router.post("/sync", response_model=TimeEntrySyncResponse)
async def sync_time_entries(
    sync_request: TimeEntrySyncRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Bulk sync time entries from extension
    Handles deduplication and conflict resolution
    """
    subscription = db.query(Subscription).filter(
        Subscription.user_id == current_user.id
    ).first()

    synced_count = 0

    for entry_data in sync_request.entries:
        # Check subscription limits
        if not subscription.can_track_entry():
            raise HTTPException(
                status_code=403,
                detail=f"Monthly entry limit reached ({subscription.features['max_entries_per_month']}). Upgrade to Pro for unlimited tracking."
            )

        # Check for duplicate using client_entry_id
        if entry_data.client_entry_id:
            existing = db.query(TimeEntry).filter(
                TimeEntry.user_id == current_user.id,
                TimeEntry.client_entry_id == entry_data.client_entry_id
            ).first()

            if existing:
                continue  # Skip duplicate

        # Create entry
        entry = TimeEntry(
            user_id=current_user.id,
            **entry_data.dict()
        )
        db.add(entry)

        # Update subscription counter
        subscription.increment_usage('entries')
        synced_count += 1

    db.commit()

    return {
        "success": True,
        "synced_count": synced_count,
        "message": f"Synced {synced_count} entries"
    }


@router.get("/", response_model=List[TimeEntryResponse])
async def get_time_entries(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    project_id: Optional[int] = Query(None),
    limit: int = Query(100, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get time entries with filters"""
    query = db.query(TimeEntry).filter(TimeEntry.user_id == current_user.id)

    if start_date:
        start_ts = int(datetime.fromisoformat(start_date).timestamp() * 1000)
        query = query.filter(TimeEntry.start_time >= start_ts)

    if end_date:
        end_ts = int(datetime.fromisoformat(end_date).timestamp() * 1000)
        query = query.filter(TimeEntry.start_time <= end_ts)

    if project_id:
        query = query.filter(TimeEntry.project_id == project_id)

    entries = query.order_by(TimeEntry.start_time.desc()).limit(limit).all()
    return entries


@router.post("/", response_model=TimeEntryResponse)
async def create_time_entry(
    entry_data: TimeEntryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create single time entry"""
    subscription = db.query(Subscription).filter(
        Subscription.user_id == current_user.id
    ).first()

    if not subscription.can_track_entry():
        raise HTTPException(
            status_code=403,
            detail="Monthly entry limit reached. Upgrade to Pro."
        )

    entry = TimeEntry(
        user_id=current_user.id,
        **entry_data.dict()
    )
    db.add(entry)
    subscription.increment_usage('entries')

    db.commit()
    db.refresh(entry)
    return entry


@router.patch("/{entry_id}", response_model=TimeEntryResponse)
async def update_time_entry(
    entry_id: int,
    entry_update: TimeEntryUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update time entry"""
    entry = db.query(TimeEntry).filter(
        TimeEntry.id == entry_id,
        TimeEntry.user_id == current_user.id
    ).first()

    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")

    update_data = entry_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(entry, field, value)

    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/{entry_id}")
async def delete_time_entry(
    entry_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete time entry"""
    entry = db.query(TimeEntry).filter(
        TimeEntry.id == entry_id,
        TimeEntry.user_id == current_user.id
    ).first()

    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")

    db.delete(entry)
    db.commit()
    return {"message": "Entry deleted"}
