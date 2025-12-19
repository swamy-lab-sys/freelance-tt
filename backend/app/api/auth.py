"""
Authentication API - Registration, Login, Token Management
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token, get_current_user
from app.models.user import User
from app.models.subscription import Subscription
from app.schemas.user import UserCreate, UserLogin, TokenResponse, UserResponse
from app.core.config import settings

router = APIRouter()


@router.post("/register", response_model=TokenResponse)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Register new user
    Creates user account and free subscription
    """
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create user
    user = User(
        email=user_data.email,
        name=user_data.name,
        hashed_password=hash_password(user_data.password),
        is_active=True,
        is_verified=False
    )
    db.add(user)
    db.flush()  # Get user.id without committing

    # Create free subscription
    subscription = Subscription(
        user_id=user.id,
        plan="free",
        status="active",
        features={
            "max_projects": settings.FREE_MAX_PROJECTS,
            "max_entries_per_month": settings.FREE_MAX_ENTRIES_PER_MONTH,
            "ai_reports_per_month": settings.FREE_AI_REPORTS_PER_MONTH,
            "pdf_export": False,
            "api_access": False
        }
    )
    db.add(subscription)
    db.commit()
    db.refresh(user)

    # Generate token
    access_token = create_access_token(data={"sub": user.id})

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }


@router.post("/login", response_model=TokenResponse)
async def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """
    Login user and return JWT token
    """
    user = db.query(User).filter(User.email == login_data.email).first()

    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=401, detail="Account is inactive")

    # Generate token
    access_token = create_access_token(data={"sub": user.id})

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }


@router.get("/verify", response_model=UserResponse)
async def verify_token(current_user: User = Depends(get_current_user)):
    """
    Verify JWT token and return user info
    Used by extension to validate stored tokens
    """
    return current_user


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """
    Logout user (token invalidation happens client-side)
    """
    return {"message": "Logged out successfully"}
