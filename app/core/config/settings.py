"""Application settings loaded from environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Global application settings.

    Reads from environment variables and .env file.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database type: "sqlite" or "postgres"
    DATABASE_TYPE: str = "sqlite"

    # Legacy SQLite URL (kept for backwards compatibility)
    DATABASE_URL: str = "sqlite+aiosqlite:///data/events.db"

    # PostgreSQL connection settings
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "market_signals"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = ""

    # Connection pooling (PostgreSQL)
    POOL_SIZE: int = 5
    POOL_MAX_OVERFLOW: int = 10

    # Feature flags
    ENABLE_TIMESCALE: bool = False
    ENABLE_METRICS: bool = True
    ENABLE_REPLAY: bool = True

    # Notifications
    TELEGRAM_BOT_TOKEN: str = ""
    DEFAULT_CHAT_ID: str = ""
    ENABLE_NOTIFICATIONS: bool = False
    ENABLE_RULES: bool = True
    ENABLE_QUEUE: bool = True
    MAX_NOTIFICATION_RETRIES: int = 3

    # Intelligence
    ENABLE_ENTITY_EXTRACTION: bool = True
    ENABLE_TOPIC_CLASSIFICATION: bool = True
    ENABLE_COMPANY_MAPPING: bool = True
    ENABLE_SECTOR_MAPPING: bool = True
    FUZZY_MATCH_THRESHOLD: float = 85.0

    # Graph Engine
    ENABLE_RELATIONSHIPS: bool = True

    # Validation Engine

    # AI Orchestration Layer
    ENABLE_AI: bool = True
    ENABLE_GROQ: bool = True
    ENABLE_GEMINI: bool = True
    ENABLE_AI_CACHE: bool = True
    AI_PROVIDER_ORDER: str = "groq,gemini,mock"
    MAX_AI_RETRIES: int = 2
    AI_TIMEOUT: int = 30

    # Market Reasoning Engine
    ENABLE_REASONING: bool = True
    ENABLE_HALLUCINATION_CHECKS: bool = True
    MAX_REASONING_RETRIES: int = 3

    GROQ_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None

    # Logging
    LOG_LEVEL: str = "INFO"

    # Security / Auth
    JWT_SECRET_KEY: str = "changeme_in_production_secret_key"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    INITIAL_ADMIN_USER: str = "admin"
    INITIAL_ADMIN_PASSWORD: str = "changeme"

    # HTTP Client
    REQUEST_TIMEOUT: int = 30

    # Retry
    MAX_RETRIES: int = 3

    # Scheduler default poll interval (seconds)
    DEFAULT_INTERVAL: int = 300

    @property
    def effective_database_url(self) -> str:
        """Return the database URL based on DATABASE_TYPE.

        For 'postgres', builds the URL from individual connection fields.
        For 'sqlite', returns the legacy DATABASE_URL.
        """
        if self.DATABASE_TYPE == "postgres":
            return (
                f"postgresql+asyncpg://{self.POSTGRES_USER}"
                f":{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}"
                f"/{self.POSTGRES_DB}"
            )
        return self.DATABASE_URL

    @property
    def is_postgres(self) -> bool:
        """Check if the database backend is PostgreSQL."""
        return self.DATABASE_TYPE == "postgres"

    @property
    def db_path(self) -> Path:
        """Extract the SQLite file path from the DATABASE_URL."""
        # sqlite+aiosqlite:///data/events.db -> data/events.db
        raw = self.DATABASE_URL.replace("sqlite+aiosqlite:///", "")
        return Path(raw)


def get_settings() -> Settings:
    """Factory function returning a Settings instance."""
    return Settings()
