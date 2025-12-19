"""
Todo schemas - Request/Response models for todos
"""
from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional, List


class TodoBase(BaseModel):
    title: str = Field(..., max_length=200, min_length=1)
    description: Optional[str] = None
    project_id: Optional[int] = None
    status: str = Field(default="pending", pattern="^(pending|in_progress|completed)$")
    priority: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    due_date: Optional[datetime] = None
    tags: List[str] = []


class TodoCreate(TodoBase):
    pass


class TodoUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200, min_length=1)
    description: Optional[str] = None
    project_id: Optional[int] = None
    status: Optional[str] = Field(None, pattern="^(pending|in_progress|completed)$")
    priority: Optional[str] = Field(None, pattern="^(low|medium|high|critical)$")
    due_date: Optional[datetime] = None
    tags: Optional[List[str]] = None


class TodoResponse(TodoBase):
    id: int
    user_id: int
    is_archived: bool
    archived_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
