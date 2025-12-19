"""
Time Entry schemas
"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class TimeEntryBase(BaseModel):
    title: Optional[str] = None
    url: Optional[str] = None
    domain: Optional[str] = None
    start_time: int  # Unix timestamp in milliseconds
    end_time: Optional[int] = None
    duration: int = 0
    project_id: Optional[int] = None
    is_manual: bool = False
    is_idle: bool = False
    notes: Optional[str] = None


class TimeEntryCreate(TimeEntryBase):
    client_entry_id: Optional[str] = None


class TimeEntrySyncRequest(BaseModel):
    entries: List[TimeEntryCreate]


class TimeEntryUpdate(BaseModel):
    title: Optional[str] = None
    project_id: Optional[int] = None
    notes: Optional[str] = None
    duration: Optional[int] = None


class TimeEntryResponse(TimeEntryBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class TimeEntrySyncResponse(BaseModel):
    success: bool
    synced_count: int
    message: str
