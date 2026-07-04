"""Tests for the application configuration."""

import os
from unittest.mock import patch

from app.core.config.settings import Settings


def test_settings_default_values():
    """Verify default values are loaded correctly."""
    settings = Settings()
    assert settings.DATABASE_URL.startswith("sqlite+aiosqlite://")
    assert settings.ENABLE_METRICS is True
    assert settings.ENABLE_NOTIFICATIONS is False


def test_settings_environment_override():
    """Verify environment variables override defaults."""
    with patch.dict(
        os.environ,
        {
            "DATABASE_URL": "postgresql+asyncpg://user:pass@localhost/db",
            "ENABLE_METRICS": "false",
        },
    ):
        settings = Settings()
        assert settings.DATABASE_URL == "postgresql+asyncpg://user:pass@localhost/db"
        assert settings.ENABLE_METRICS is False
