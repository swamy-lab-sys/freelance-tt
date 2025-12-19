"""
TimeEntry model - Individual time tracking sessions
"""
from sqlalchemy import Column, Integer, String, BigInteger, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class TimeEntry(Base):
    __tablename__ = "time_entries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)

    # Session details
    title = Column(String, nullable=True)
    url = Column(String, nullable=True)
    domain = Column(String, nullable=True)

    # Timing (stored as Unix timestamps in milliseconds)
    start_time = Column(BigInteger, nullable=False)
    end_time = Column(BigInteger, nullable=True)
    duration = Column(BigInteger, default=0)  # Duration in milliseconds

    # Metadata
    is_manual = Column(Boolean, default=False)
    is_idle = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)

    # Client ID for deduplication from extension
    client_entry_id = Column(String, nullable=True, index=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="time_entries")
    project = relationship("Project", back_populates="time_entries")

    def __repr__(self):
        return f"<TimeEntry {self.id} - {self.duration}ms>"

    @property
    def duration_hours(self):
        """Get duration in hours (decimal)"""
        return self.duration / 1000 / 60 / 60

    @property
    def billable_amount(self):
        """Calculate billable amount if project has hourly rate"""
        if self.project and self.project.hourly_rate:
            return self.duration_hours * self.project.hourly_rate
        return 0.0
