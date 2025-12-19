"""
Project schemas
"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class ProjectBase(BaseModel):
    name: str
    client_name: Optional[str] = None
    description: Optional[str] = None
    color: str = "#10b981"
    hourly_rate: float = 0.0
    url_patterns: List[str] = []


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    client_name: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = None
    hourly_rate: Optional[float] = None
    url_patterns: Optional[List[str]] = None
    is_active: Optional[bool] = None
    is_archived: Optional[bool] = None


class ProjectResponse(ProjectBase):
    id: int
    user_id: int
    is_active: bool
    is_archived: bool
    created_at: datetime

    class Config:
        from_attributes = True
