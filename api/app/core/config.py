from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str
    REDIS_URL: str
    
    # Telegram
    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_WEBHOOK_URL: str
    TELEGRAM_WEBHOOK_SECRET: str

    # API
    API_SECRET_KEY: str
    API_PORT: int
    API_HOST: str

    # Stripe
    STRIPE_SECRET_KEY: str
    STRIPE_PUBLISHABLE_KEY: str
    STRIPE_WEBHOOK_SECRET: str

    # AI Configuration
    NOVITA_API_KEY: str
    NOVITA_BASE_URL: str

    # Token Configuration
    DEFAULT_FREE_TOKENS: int
    TOKEN_COST_PER_MESSAGE: int
    LOW_BALANCE_THRESHOLD: int

    # Background Worker
    REDIS_QUEUE_URL: str

    # Environment
    ENVIRONMENT: str
    LOG_LEVEL: str

    # Security
    CORS_ORIGINS: List[str]
    
    class Config:
        env_file = ".env"

import sys
from pydantic import ValidationError
try:
    settings = Settings()
except ValidationError as e:
    print("\n[ERROR] Missing or invalid environment variables in .env file:")
    print(e)
    sys.exit(1)
