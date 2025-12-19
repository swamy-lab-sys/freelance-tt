"""
Subscription schemas
"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict


class SubscriptionResponse(BaseModel):
    id: int
    user_id: int
    plan: str
    status: str
    stripe_customer_id: Optional[str]
    current_period_end: Optional[datetime]
    cancel_at_period_end: bool
    projects_count: int
    entries_this_month: int
    ai_reports_this_month: int
    features: Dict

    class Config:
        from_attributes = True


class CheckoutSessionCreate(BaseModel):
    price_id: str


class CheckoutSessionResponse(BaseModel):
    checkout_url: str
