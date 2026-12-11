"""Application settings loaded from environment variables / .env file."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # General
    APP_NAME: str = "E-commerce API"
    APP_VERSION: str = "1.2.0"
    ENVIRONMENT: Literal["development", "test", "production"] = "development"

    # Infrastructure
    DATABASE_URL: str
    REDIS_URL: str = "redis://localhost:6379/0"
    DB_ECHO: bool = False

    # Security
    SECRET_KEY: str = Field(min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, gt=0)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, gt=0)
    CORS_ORIGINS: list[str] = []

    # Login rate limiting (backed by Redis)
    RATE_LIMIT_ENABLED: bool = True
    LOGIN_RATE_LIMIT_ATTEMPTS: int = Field(default=5, gt=0)
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, gt=0)

    # Demo data (see app/scripts/seed.py). Meant for local tests and the public demo only.
    SEED_DEMO_DATA: bool = False
    DEMO_ADMIN_EMAIL: str = "admin@demo.com"
    DEMO_ADMIN_PASSWORD: str = "Admin@1234"
    DEMO_CUSTOMER_EMAIL: str = "cliente@demo.com"
    DEMO_CUSTOMER_PASSWORD: str = "Cliente@1234"

    @field_validator("DATABASE_URL")
    @classmethod
    def use_async_driver(cls, value: str) -> str:
        """Accept plain URLs (as given by Render, Heroku, etc.) and switch them to the asyncpg driver."""
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+asyncpg://" + value[len(prefix) :]
        return value

    @field_validator("SECRET_KEY")
    @classmethod
    def reject_placeholder_secret(cls, value: str) -> str:
        if "change-me" in value.lower() or "your-secret-key" in value.lower():
            raise ValueError("SECRET_KEY still has the placeholder value; generate a real one")
        return value

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
