"""
Reminders API - Time-based notification endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.reminder import Reminder
from app.schemas.reminder import ReminderCreate, ReminderUpdate, ReminderResponse, ReminderSnooze

router = APIRouter()


@router.get("/", response_model=List[ReminderResponse])
async def get_reminders(
    status: Optional[str] = Query(None, regex="^(scheduled|triggered|snoozed|completed|missed)$"),
    upcoming_only: bool = False,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's reminders"""
    query = db.query(Reminder).filter(Reminder.user_id == current_user.id)

    if status:
        query = query.filter(Reminder.status == status)

    if upcoming_only:
        query = query.filter(
            Reminder.status == 'scheduled',
            Reminder.scheduled_time >= datetime.utcnow()
        )

    query = query.order_by(Reminder.scheduled_time.asc())

    offset = (page - 1) * limit
    reminders = query.offset(offset).limit(limit).all()

    return reminders


@router.post("/", response_model=ReminderResponse, status_code=201)
async def create_reminder(
    reminder_data: ReminderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create new reminder"""
    # Generate unique alarm name
    timestamp = int(reminder_data.scheduled_time.timestamp())
    alarm_name = f"reminder_{current_user.id}_{timestamp}"

    reminder = Reminder(
        user_id=current_user.id,
        alarm_name=alarm_name,
        **reminder_data.dict()
    )
    db.add(reminder)
    db.commit()
    db.refresh(reminder)

    return reminder


@router.get("/upcoming", response_model=List[ReminderResponse])
async def get_upcoming_reminders(
    hours: int = Query(24, ge=1, le=168),  # Next 1-168 hours (1 week)
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get reminders in next N hours"""
    now = datetime.utcnow()
    until = now + timedelta(hours=hours)

    reminders = db.query(Reminder).filter(
        Reminder.user_id == current_user.id,
        Reminder.status == 'scheduled',
        Reminder.scheduled_time >= now,
        Reminder.scheduled_time <= until
    ).order_by(Reminder.scheduled_time.asc()).all()

    return reminders


@router.get("/{reminder_id}", response_model=ReminderResponse)
async def get_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific reminder"""
    reminder = db.query(Reminder).filter(
        Reminder.id == reminder_id,
        Reminder.user_id == current_user.id
    ).first()

    if not reminder:
        raise HTTPException(404, "Reminder not found")

    return reminder


@router.patch("/{reminder_id}", response_model=ReminderResponse)
async def update_reminder(
    reminder_id: int,
    reminder_update: ReminderUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update reminder"""
    reminder = db.query(Reminder).filter(
        Reminder.id == reminder_id,
        Reminder.user_id == current_user.id
    ).first()

    if not reminder:
        raise HTTPException(404, "Reminder not found")

    update_data = reminder_update.dict(exclude_unset=True)

    # If scheduled_time changes, update alarm_name
    if 'scheduled_time' in update_data:
        new_time = update_data['scheduled_time']
        timestamp = int(new_time.timestamp())
        reminder.alarm_name = f"reminder_{current_user.id}_{timestamp}"

    for field, value in update_data.items():
        setattr(reminder, field, value)

    db.commit()
    db.refresh(reminder)
    return reminder


@router.post("/{reminder_id}/snooze", response_model=ReminderResponse)
async def snooze_reminder(
    reminder_id: int,
    snooze_data: ReminderSnooze,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Snooze reminder for N minutes"""
    reminder = db.query(Reminder).filter(
        Reminder.id == reminder_id,
        Reminder.user_id == current_user.id
    ).first()

    if not reminder:
        raise HTTPException(404, "Reminder not found")

    # Update snoozed_until and create new scheduled_time
    new_time = datetime.utcnow() + timedelta(minutes=snooze_data.minutes)

    reminder.status = 'scheduled'  # Reset to scheduled
    reminder.snoozed_until = new_time
    reminder.scheduled_time = new_time
    reminder.snooze_count += 1

    # Update alarm_name
    timestamp = int(new_time.timestamp())
    reminder.alarm_name = f"reminder_{current_user.id}_{timestamp}"

    db.commit()
    db.refresh(reminder)
    return reminder


@router.post("/{reminder_id}/complete")
async def complete_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark reminder as completed"""
    reminder = db.query(Reminder).filter(
        Reminder.id == reminder_id,
        Reminder.user_id == current_user.id
    ).first()

    if not reminder:
        raise HTTPException(404, "Reminder not found")

    reminder.status = 'completed'
    reminder.triggered_at = datetime.utcnow()

    # If repeat, create next occurrence
    if reminder.repeat_type != 'none':
        next_reminder = create_next_occurrence(reminder, db, current_user.id)
        if next_reminder:
            db.add(next_reminder)

    db.commit()

    return {"message": "Reminder completed successfully"}


@router.delete("/{reminder_id}")
async def delete_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete reminder"""
    reminder = db.query(Reminder).filter(
        Reminder.id == reminder_id,
        Reminder.user_id == current_user.id
    ).first()

    if not reminder:
        raise HTTPException(404, "Reminder not found")

    db.delete(reminder)
    db.commit()

    return {"message": "Reminder deleted successfully"}


def create_next_occurrence(reminder: Reminder, db: Session, user_id: int) -> Optional[Reminder]:
    """Create next recurring reminder"""
    next_time = None

    if reminder.repeat_type == 'daily':
        next_time = reminder.scheduled_time + timedelta(days=1)
    elif reminder.repeat_type == 'weekly':
        next_time = reminder.scheduled_time + timedelta(weeks=1)
    elif reminder.repeat_type == 'monthly':
        next_time = reminder.scheduled_time + timedelta(days=30)
    elif reminder.repeat_type == 'custom' and reminder.repeat_interval:
        next_time = reminder.scheduled_time + timedelta(minutes=reminder.repeat_interval)

    # Check if we should stop repeating
    if next_time and reminder.repeat_until and next_time > reminder.repeat_until:
        return None

    if next_time:
        timestamp = int(next_time.timestamp())
        return Reminder(
            user_id=user_id,
            todo_id=reminder.todo_id,
            title=reminder.title,
            message=reminder.message,
            scheduled_time=next_time,
            priority=reminder.priority,
            is_most_important=reminder.is_most_important,
            repeat_type=reminder.repeat_type,
            repeat_interval=reminder.repeat_interval,
            repeat_until=reminder.repeat_until,
            alarm_name=f"reminder_{user_id}_{timestamp}"
        )

    return None
