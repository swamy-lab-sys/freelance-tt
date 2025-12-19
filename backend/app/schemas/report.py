"""
Report schemas
"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict, List


class ReportGenerateRequest(BaseModel):
    period: str = "today"  # 'today', 'week', 'month', or custom dates
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    report_type: str = "summary"  # 'summary', 'detailed', 'professional', 'invoice'
    project_ids: Optional[List[int]] = None


class ReportResponse(BaseModel):
    id: int
    user_id: int
    title: str
    period_start: datetime
    period_end: datetime
    report_type: str
    content: str
    summary_stats: Optional[Dict]
    created_at: datetime

    class Config:
        from_attributes = True


class ReportGenerateResponse(BaseModel):
    success: bool
    report: str
    report_id: Optional[int] = None
    summary_stats: Optional[Dict] = None
