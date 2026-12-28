"""Settings from .env with pydantic-settings. (Milestone 1)

Docs: https://fastapi.tiangolo.com/advanced/settings/
"""

from functools import lru_cache
import os
from typing import Annotated

from fastapi import Depends
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Two examples. pydantic-settings reads APP_NAME and DATABASE_URL from .env
    app_name: str = "Dhaba Express Online"
    database_url: str = "sqlite:///./db/dhaba.db"

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_postgres_url(cls, value):
        if isinstance(value, str):
            for prefix in ("postgres://", "postgresql://"):
                if value.startswith(prefix):
                    return "postgresql+psycopg://" + value[len(prefix):]
        return value

    secret_key: str = Field(min_length=32)
    algorithm: str = "HS256"
    token_minutes: int = Field(default=30, ge=1, le=1440)
    staff_username: str = "owner"
    staff_password: str = Field(min_length=8)
    stoves: int = Field(default=2, ge=1, le=10)
    cook_seconds: float = Field(default=2, ge=0)
    payment_timeout: float = Field(default=2, gt=0)
    payment_fail_rate: float = Field(default=0.2, ge=0, le=1)
    payment_max_delay: float = Field(default=3, ge=0)
    weather_url: str = "https://api.open-meteo.com/v1/forecast"
    city_lat: float = 24.86
    city_lon: float = 67.01
    poll_seconds: float = Field(default=0.5, gt=0)
    events_max_seconds: float = Field(default=300, gt=0)

    @model_validator(mode="after")
    def validate_hosted_settings(self):
        if os.environ.get("VERCEL") == "1":
            if not self.database_url.startswith("postgresql+psycopg://"):
                raise ValueError("Vercel requires a persistent PostgreSQL database")
            if self.events_max_seconds > 45:
                raise ValueError("Vercel EVENTS_MAX_SECONDS must be 45 or less")
            if self.secret_key.startswith("change-me") or self.staff_password == "change-me-please":
                raise ValueError("Replace demo placeholder credentials")
        return self



@lru_cache
def get_settings() -> Settings:
    """Read .env once. Every later call returns the same object."""
    return Settings()


SettingsDep = Annotated[Settings, Depends(get_settings)]
