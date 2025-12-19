"""
Core Configuration - FreelanceFlow Backend
Loads all environment variables and provides app configuration
"""
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    APP_NAME: str = "FreelanceFlow API"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    # Database
    DATABASE_URL: str

    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days

    # CORS
    CORS_ORIGINS: List[str] = ["*"]

    # Stripe
    STRIPE_SECRET_KEY: str
    STRIPE_PUBLISHABLE_KEY: str
    STRIPE_WEBHOOK_SECRET: str
    STRIPE_PRICE_MONTHLY: str
    STRIPE_PRICE_LIFETIME: str

    # AI
    AI_PROVIDER: str = "claude"  # or 'openai'
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""

    # Email (Optional)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""

    # Subscription Limits
    FREE_MAX_PROJECTS: int = 3
    FREE_MAX_ENTRIES_PER_MONTH: int = 100
    FREE_AI_REPORTS_PER_MONTH: int = 5

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
