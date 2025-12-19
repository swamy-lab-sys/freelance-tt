"""
Todo model - Task management for freelancers
"""
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class Todo(Base):
    __tablename__ = "todos"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)

    # Content
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)

    # Status & Priority
    status = Column(String(20), default="pending", index=True)  # pending, in_progress, completed
    priority = Column(String(20), default="medium", index=True)  # low, medium, high, critical

    # Scheduling
    due_date = Column(DateTime, nullable=True, index=True)

    # Organization
    tags = Column(JSON, default=list)

    # Archival
    is_archived = Column(Boolean, default=False, index=True)
    archived_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="todos")
    project = relationship("Project", backref="todos")
    reminders = relationship("Reminder", back_populates="todo", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Todo {self.id}: {self.title} ({self.status})>"
