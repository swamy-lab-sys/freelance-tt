"""
Reports API - AI-powered report generation
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.time_entry import TimeEntry
from app.models.report import Report
from app.models.subscription import Subscription
from app.schemas.report import ReportGenerateRequest, ReportResponse, ReportGenerateResponse
from app.services.ai_report_generator import AIReportGenerator

router = APIRouter()
ai_generator = AIReportGenerator()


@router.post("/generate", response_model=ReportGenerateResponse)
async def generate_report(
    request: ReportGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate AI-powered work report"""

    # Check subscription limits
    subscription = db.query(Subscription).filter(
        Subscription.user_id == current_user.id
    ).first()

    if not subscription.can_generate_ai_report():
        raise HTTPException(
            status_code=403,
            detail=f"AI report limit reached ({subscription.features['ai_reports_per_month']}/month). Upgrade to Pro for unlimited reports."
        )

    # Get date range
    if request.period == "today":
        start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = datetime.now()
    elif request.period == "yesterday":
        start_date = (datetime.now() - timedelta(days=1)).replace(hour=0, minute=0, second=0)
        end_date = datetime.now().replace(hour=0, minute=0, second=0)
    elif request.period == "week":
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
    elif request.period == "month":
        start_date = datetime.now() - timedelta(days=30)
        end_date = datetime.now()
    elif request.start_date and request.end_date:
        start_date = request.start_date
        end_date = request.end_date
    else:
        raise HTTPException(status_code=400, detail="Invalid period")

    # Query time entries
    start_ts = int(start_date.timestamp() * 1000)
    end_ts = int(end_date.timestamp() * 1000)

    query = db.query(TimeEntry).filter(
        TimeEntry.user_id == current_user.id,
        TimeEntry.start_time >= start_ts,
        TimeEntry.start_time <= end_ts
    )

    if request.project_ids:
        query = query.filter(TimeEntry.project_id.in_(request.project_ids))

    time_entries = query.all()

    if not time_entries:
        raise HTTPException(
            status_code=404,
            detail="No time entries found for the selected period"
        )

    # Generate report using AI
    try:
        report_content, generation_time = ai_generator.generate_report(
            time_entries=time_entries,
            report_type=request.report_type,
            user_name=current_user.name or "Freelancer"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {str(e)}")

    # Calculate summary stats
    total_duration = sum(e.duration for e in time_entries)
    summary_stats = {
        "total_hours": round(total_duration / 1000 / 60 / 60, 2),
        "total_sessions": len(time_entries),
        "date_range": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat()
        }
    }

    # Save report to database
    report = Report(
        user_id=current_user.id,
        title=f"Work Report - {start_date.strftime('%b %d')} to {end_date.strftime('%b %d, %Y')}",
        period_start=start_date,
        period_end=end_date,
        report_type=request.report_type,
        content=report_content,
        summary_stats=summary_stats,
        ai_model=ai_generator.model,
        generation_time=generation_time
    )
    db.add(report)

    # Update subscription usage
    subscription.increment_usage('ai_reports')

    db.commit()
    db.refresh(report)

    return {
        "success": True,
        "report": report_content,
        "report_id": report.id,
        "summary_stats": summary_stats
    }


@router.get("/", response_model=List[ReportResponse])
async def get_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all generated reports"""
    reports = db.query(Report).filter(
        Report.user_id == current_user.id
    ).order_by(Report.created_at.desc()).limit(50).all()

    return reports


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific report"""
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.user_id == current_user.id
    ).first()

    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    return report
