from functools import lru_cache

from pydantic import EmailStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ---
    PROJECT_NAME: str = "Flowboard — Micro-Kanban API"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    # --- PostgreSQL ---
    POSTGRES_USER: str = "flowboard"
    POSTGRES_PASSWORD: str = "flowboard"
    POSTGRES_DB: str = "flowboard"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432

    # --- JWT ---
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- SMTP (async email) ---
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_USE_TLS: bool = False
    EMAILS_FROM_EMAIL: EmailStr = "no-reply@flowboard.dev"
    EMAILS_FROM_NAME: str = "Flowboard"

    @property
    def database_url(self) -> str:
        """Async SQLAlchemy DSN using the asyncpg driver."""
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
