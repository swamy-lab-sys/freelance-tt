"""
Subscription model - Tracks user's plan and Stripe integration
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)

    # Plan details
    plan = Column(String, default="free")  # 'free', 'pro_monthly', 'pro_lifetime'
    status = Column(String, default="active")  # 'active', 'canceled', 'past_due'

    # Stripe
    stripe_customer_id = Column(String, unique=True, nullable=True)
    stripe_subscription_id = Column(String, nullable=True)
    stripe_price_id = Column(String, nullable=True)

    # Billing cycle
    current_period_start = Column(DateTime, nullable=True)
    current_period_end = Column(DateTime, nullable=True)
    cancel_at_period_end = Column(Boolean, default=False)

    # Usage tracking (resets monthly)
    projects_count = Column(Integer, default=0)
    entries_this_month = Column(Integer, default=0)
    ai_reports_this_month = Column(Integer, default=0)
    last_reset_date = Column(DateTime, default=datetime.utcnow)

    # Feature flags (JSON for flexibility)
    features = Column(JSON, default={
        "max_projects": 3,
        "max_entries_per_month": 100,
        "ai_reports_per_month": 5,
        "pdf_export": False,
        "api_access": False,
        "priority_support": False
    })

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="subscription")

    def __repr__(self):
        return f"<Subscription {self.plan} for user {self.user_id}>"

    def is_pro(self):
        """Check if user has Pro plan"""
        return self.plan in ['pro_monthly', 'pro_lifetime']

    def can_create_project(self):
        """Check if user can create more projects"""
        if self.is_pro():
            return True
        return self.projects_count < self.features.get('max_projects', 3)

    def can_track_entry(self):
        """Check if user can track more entries this month"""
        if self.is_pro():
            return True
        return self.entries_this_month < self.features.get('max_entries_per_month', 100)

    def can_generate_ai_report(self):
        """Check if user can generate more AI reports this month"""
        if self.is_pro():
            return True
        return self.ai_reports_this_month < self.features.get('ai_reports_per_month', 5)

    def increment_usage(self, metric: str):
        """Increment usage counter"""
        if metric == 'projects':
            self.projects_count += 1
        elif metric == 'entries':
            self.entries_this_month += 1
        elif metric == 'ai_reports':
            self.ai_reports_this_month += 1

    def reset_monthly_limits(self):
        """Reset monthly usage counters"""
        self.entries_this_month = 0
        self.ai_reports_this_month = 0
        self.last_reset_date = datetime.utcnow()
