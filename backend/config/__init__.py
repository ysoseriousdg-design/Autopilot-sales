"""
Autopilot Sales - Core Configuration

Centralized settings and configuration management for the entire backend.
Uses pydantic-settings to load from environment variables and .env files.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Application
    app_name: str = "Autopilot Sales"
    debug: bool = False
    environment: str = "development"

    # Database (Supabase/PostgreSQL)
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/autopilot_sales"
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = None

    # OpenAI
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"

    # Google Gemini
    gemini_api_key: Optional[str] = None
    gemini_model: str = "gemini-2.0-flash"

    # Email (SendGrid)
    sendgrid_api_key: Optional[str] = None
    from_email: str = "hello@autopilotsales.ai"

    # Calendar (Cal.com)
    calcom_api_key: Optional[str] = None
    calcom_event_type_id: Optional[int] = None

    # Stripe
    stripe_secret_key: Optional[str] = None
    stripe_webhook_secret: Optional[str] = None

    # Subscription Pricing
    automated_tier_price: int = 9900  # $99/mo in cents
    scale_tier_price: int = 24900     # $249/mo in cents
    automated_tier_credits: int = 500
    scale_tier_credits: int = 2500

    # Outreach Defaults
    daily_outreach_limit: int = 50
    reply_check_interval_minutes: int = 15

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()