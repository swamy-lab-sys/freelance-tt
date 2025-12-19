"""
Reminder schemas - Request/Response models for reminders
"""
from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional


class ReminderBase(BaseModel):
    title: str = Field(..., max_length=200, min_length=1)
    message: Optional[str] = None
    scheduled_time: datetime
    priority: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    is_most_important: bool = False
    repeat_type: str = Field(default="none", pattern="^(none|daily|weekly|monthly|custom)$")
    repeat_interval: Optional[int] = Field(None, ge=1)  # Minutes
    repeat_until: Optional[datetime] = None
    todo_id: Optional[int] = None

    @validator('scheduled_time')
    def validate_future_time(cls, v):
        if v < datetime.utcnow():
            raise ValueError('Scheduled time must be in the future')
        return v

    @validator('repeat_until')
    def validate_repeat_until(cls, v, values):
        if v and 'scheduled_time' in values:
            if v <= values['scheduled_time']:
                raise ValueError('repeat_until must be after scheduled_time')
        return v


class ReminderCreate(ReminderBase):
    pass


class ReminderUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200, min_length=1)
    message: Optional[str] = None
    scheduled_time: Optional[datetime] = None
    priority: Optional[str] = Field(None, pattern="^(low|medium|high|critical)$")
    is_most_important: Optional[bool] = None
    repeat_type: Optional[str] = Field(None, pattern="^(none|daily|weekly|monthly|custom)$")
    repeat_interval: Optional[int] = Field(None, ge=1)
    repeat_until: Optional[datetime] = None


class ReminderResponse(ReminderBase):
    id: int
    user_id: int
    status: str
    triggered_at: Optional[datetime]
    snoozed_until: Optional[datetime]
    snooze_count: int
    alarm_name: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ReminderSnooze(BaseModel):
    minutes: int = Field(..., ge=1, le=1440)  # Max 24 hours
