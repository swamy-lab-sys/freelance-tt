"""
Report model - Generated AI reports
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON ,Float
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Report metadata
    title = Column(String, nullable=False)
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    report_type = Column(String, default="summary")  # 'summary', 'detailed', 'invoice'

    # Generated content
    content = Column(Text, nullable=False)  # Markdown formatted report
    summary_stats = Column(JSON, nullable=True)  # Quick stats for display

    # AI generation metadata
    ai_model = Column(String, nullable=True)
    generation_time = Column(Float, nullable=True)  # seconds

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="reports")

    def __repr__(self):
        return f"<Report {self.title}>"
