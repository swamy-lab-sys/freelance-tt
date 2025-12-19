"""
Payments API - Stripe integration for subscriptions
CRITICAL: This is your revenue engine
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
import stripe
from datetime import datetime
from app.core.database import get_db
from app.core.security import get_current_user
from app.core.config import settings
from app.models.user import User
from app.models.subscription import Subscription
from app.schemas.subscription import CheckoutSessionCreate, CheckoutSessionResponse, SubscriptionResponse

router = APIRouter()

# Configure Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY


@router.post("/checkout", response_model=CheckoutSessionResponse)
async def create_checkout_session(
    request: CheckoutSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create Stripe Checkout session for subscription purchase
    This is where the money comes in
    """
    subscription_db = db.query(Subscription).filter(
        Subscription.user_id == current_user.id
    ).first()

    try:
        # Create or get Stripe customer
        if not subscription_db.stripe_customer_id:
            customer = stripe.Customer.create(
                email=current_user.email,
                name=current_user.name,
                metadata={"user_id": current_user.id}
            )
            subscription_db.stripe_customer_id = customer.id
            db.commit()
        else:
            customer_id = subscription_db.stripe_customer_id

        # Determine if it's a subscription or one-time payment
        is_lifetime = "lifetime" in request.price_id

        if is_lifetime:
            # One-time payment for lifetime access
            checkout_session = stripe.checkout.Session.create(
                customer=subscription_db.stripe_customer_id,
                payment_method_types=["card"],
                mode="payment",
                line_items=[{
                    "price": request.price_id,
                    "quantity": 1
                }],
                success_url="https://freelanceflow.app/success?session_id={CHECKOUT_SESSION_ID}",
                cancel_url="https://freelanceflow.app/pricing",
                metadata={
                    "user_id": current_user.id,
                    "plan_type": "pro_lifetime"
                }
            )
        else:
            # Recurring subscription
            checkout_session = stripe.checkout.Session.create(
                customer=subscription_db.stripe_customer_id,
                payment_method_types=["card"],
                mode="subscription",
                line_items=[{
                    "price": request.price_id,
                    "quantity": 1
                }],
                success_url="https://freelanceflow.app/success?session_id={CHECKOUT_SESSION_ID}",
                cancel_url="https://freelanceflow.app/pricing",
                subscription_data={
                    "metadata": {
                        "user_id": current_user.id
                    }
                }
            )

        return {"checkout_url": checkout_session.url}

    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/portal")
async def create_portal_session(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create Stripe Customer Portal session for managing subscription"""
    subscription = db.query(Subscription).filter(
        Subscription.user_id == current_user.id
    ).first()

    if not subscription.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No active subscription")

    try:
        portal_session = stripe.billing_portal.Session.create(
            customer=subscription.stripe_customer_id,
            return_url="https://freelanceflow.app/billing"
        )
        return {"portal_url": portal_session.url}

    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Stripe webhook handler - CRITICAL FOR REVENUE
    Handles subscription events and updates user access
    """
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Handle different event types
    if event["type"] == "checkout.session.completed":
        await handle_checkout_completed(event["data"]["object"], db)

    elif event["type"] == "customer.subscription.created":
        await handle_subscription_created(event["data"]["object"], db)

    elif event["type"] == "customer.subscription.updated":
        await handle_subscription_updated(event["data"]["object"], db)

    elif event["type"] == "customer.subscription.deleted":
        await handle_subscription_deleted(event["data"]["object"], db)

    elif event["type"] == "invoice.payment_succeeded":
        await handle_payment_succeeded(event["data"]["object"], db)

    elif event["type"] == "invoice.payment_failed":
        await handle_payment_failed(event["data"]["object"], db)

    return {"status": "success"}


async def handle_checkout_completed(session, db: Session):
    """Handle successful checkout"""
    user_id = int(session.get("metadata", {}).get("user_id"))
    plan_type = session.get("metadata", {}).get("plan_type", "pro_monthly")

    subscription = db.query(Subscription).filter(
        Subscription.user_id == user_id
    ).first()

    if subscription:
        subscription.plan = plan_type
        subscription.status = "active"

        # Update features based on plan
        if "pro" in plan_type:
            subscription.features = {
                "max_projects": 999999,
                "max_entries_per_month": 999999,
                "ai_reports_per_month": 999999,
                "pdf_export": True,
                "api_access": True,
                "priority_support": True
            }

        # For lifetime, set far future end date
        if "lifetime" in plan_type:
            subscription.current_period_start = datetime.utcnow()
            subscription.current_period_end = datetime(2099, 12, 31)

        db.commit()


async def handle_subscription_created(stripe_subscription, db: Session):
    """Handle new subscription creation"""
    user_id = int(stripe_subscription.get("metadata", {}).get("user_id"))

    subscription = db.query(Subscription).filter(
        Subscription.user_id == user_id
    ).first()

    if subscription:
        subscription.stripe_subscription_id = stripe_subscription["id"]
        subscription.stripe_price_id = stripe_subscription["items"]["data"][0]["price"]["id"]
        subscription.plan = "pro_monthly"
        subscription.status = stripe_subscription["status"]
        subscription.current_period_start = datetime.fromtimestamp(
            stripe_subscription["current_period_start"]
        )
        subscription.current_period_end = datetime.fromtimestamp(
            stripe_subscription["current_period_end"]
        )

        # Enable Pro features
        subscription.features = {
            "max_projects": 999999,
            "max_entries_per_month": 999999,
            "ai_reports_per_month": 999999,
            "pdf_export": True,
            "api_access": True,
            "priority_support": True
        }

        db.commit()


async def handle_subscription_updated(stripe_subscription, db: Session):
    """Handle subscription updates"""
    subscription = db.query(Subscription).filter(
        Subscription.stripe_subscription_id == stripe_subscription["id"]
    ).first()

    if subscription:
        subscription.status = stripe_subscription["status"]
        subscription.cancel_at_period_end = stripe_subscription["cancel_at_period_end"]
        subscription.current_period_end = datetime.fromtimestamp(
            stripe_subscription["current_period_end"]
        )
        db.commit()


async def handle_subscription_deleted(stripe_subscription, db: Session):
    """Handle subscription cancellation"""
    subscription = db.query(Subscription).filter(
        Subscription.stripe_subscription_id == stripe_subscription["id"]
    ).first()

    if subscription:
        subscription.plan = "free"
        subscription.status = "canceled"

        # Revert to free features
        subscription.features = {
            "max_projects": settings.FREE_MAX_PROJECTS,
            "max_entries_per_month": settings.FREE_MAX_ENTRIES_PER_MONTH,
            "ai_reports_per_month": settings.FREE_AI_REPORTS_PER_MONTH,
            "pdf_export": False,
            "api_access": False,
            "priority_support": False
        }

        db.commit()


async def handle_payment_succeeded(invoice, db: Session):
    """Handle successful payment"""
    # Log successful payment, send receipt email, etc.
    pass


async def handle_payment_failed(invoice, db: Session):
    """Handle failed payment"""
    subscription = db.query(Subscription).filter(
        Subscription.stripe_subscription_id == invoice["subscription"]
    ).first()

    if subscription:
        subscription.status = "past_due"
        db.commit()


@router.get("/subscription", response_model=SubscriptionResponse)
async def get_subscription(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user's subscription details"""
    subscription = db.query(Subscription).filter(
        Subscription.user_id == current_user.id
    ).first()

    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")

    return subscription
