"""
Note schemas - Request/Response models for notes
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List


class NoteBase(BaseModel):
    title: str = Field(..., max_length=200, min_length=1)
    content: Optional[str] = None
    project_id: Optional[int] = None
    tags: List[str] = []
    is_pinned: bool = False


class NoteCreate(NoteBase):
    pass


class NoteUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200, min_length=1)
    content: Optional[str] = None
    project_id: Optional[int] = None
    tags: Optional[List[str]] = None
    is_pinned: Optional[bool] = None


class NoteResponse(NoteBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    last_edited_at: datetime

    class Config:
        from_attributes = True
