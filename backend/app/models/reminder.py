"""
Reminder model - Time-based notifications for users
"""
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    todo_id = Column(Integer, ForeignKey("todos.id", ondelete="CASCADE"), nullable=True)

    # Content
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=True)

    # Scheduling (CRITICAL)
    scheduled_time = Column(DateTime, nullable=False, index=True)
    triggered_at = Column(DateTime, nullable=True)

    # Status
    status = Column(String(20), default="scheduled", index=True)  # scheduled, triggered, snoozed, completed, missed

    # Priority
    priority = Column(String(20), default="medium")  # low, medium, high, critical
    is_most_important = Column(Boolean, default=False, index=True)  # VIP flag

    # Repeat
    repeat_type = Column(String(20), default="none")  # none, daily, weekly, monthly, custom
    repeat_interval = Column(Integer, nullable=True)  # For custom repeat (in minutes)
    repeat_until = Column(DateTime, nullable=True)  # Stop repeating after this date

    # Snooze
    snoozed_until = Column(DateTime, nullable=True)
    snooze_count = Column(Integer, default=0)

    # Chrome Alarm ID (for syncing)
    alarm_name = Column(String(100), unique=True, nullable=True, index=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="reminders")
    todo = relationship("Todo", back_populates="reminders")

    def __repr__(self):
        return f"<Reminder {self.id}: {self.title} @ {self.scheduled_time}>"
