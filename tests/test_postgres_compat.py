"""Tests for PostgreSQL compatibility and database abstraction."""

from unittest.mock import MagicMock, patch

import pytest

from app.core.config.settings import Settings
from app.db.base import _build_engine
from app.db.timescale import (
    TimescaleManager,
    create_hypertable,
    is_timescale_available,
)

# ---------------------------------------------------------------------------
# Engine Building
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
class TestBuildEngine:
    """Tests for _build_engine with different database URLs."""

    async def test_sqlite_engine_creation(self) -> None:
        """SQLite URL creates engine with check_same_thread=False."""
        engine = _build_engine("sqlite+aiosqlite:///:memory:")
        assert engine is not None
        assert str(engine.url) == "sqlite+aiosqlite:///:memory:"
        await engine.dispose()

    async def test_postgres_engine_creation(self) -> None:
        """PostgreSQL URL creates engine with pool settings."""
        with patch("app.db.base.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                DATABASE_TYPE="postgres",
                POOL_SIZE=10,
                POOL_MAX_OVERFLOW=20,
            )
            engine = _build_engine("postgresql+asyncpg://user:pass@localhost/testdb")
            assert engine is not None
            assert "postgresql" in str(engine.url)
            assert engine.pool.size() == 10  # type: ignore[attr-defined]
            await engine.dispose()


# ---------------------------------------------------------------------------
# Database URL Computation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
class TestDatabaseURLComputation:
    """Tests for Settings.effective_database_url."""

    async def test_sqlite_default(self) -> None:
        """Default settings produce SQLite URL."""
        settings = Settings(DATABASE_TYPE="sqlite")
        assert settings.effective_database_url.startswith("sqlite")

    async def test_postgres_url(self) -> None:
        """Postgres settings produce correct URL."""
        settings = Settings(
            DATABASE_TYPE="postgres",
            POSTGRES_USER="testuser",
            POSTGRES_PASSWORD="testpass",
            POSTGRES_HOST="db.example.com",
            POSTGRES_PORT=5433,
            POSTGRES_DB="mydb",
        )
        url = settings.effective_database_url
        assert url == "postgresql+asyncpg://testuser:testpass@db.example.com:5433/mydb"

    async def test_is_postgres_property(self) -> None:
        """is_postgres returns correct boolean."""
        sqlite_settings = Settings(DATABASE_TYPE="sqlite")
        assert sqlite_settings.is_postgres is False

        pg_settings = Settings(DATABASE_TYPE="postgres")
        assert pg_settings.is_postgres is True


# ---------------------------------------------------------------------------
# TimescaleDB Abstraction
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
class TestTimescaleAbstraction:
    """Tests for TimescaleDB abstraction layer."""

    async def test_is_timescale_available_sqlite(self) -> None:
        """TimescaleDB is never available on SQLite."""
        engine = _build_engine("sqlite+aiosqlite:///:memory:")
        result = await is_timescale_available(engine)
        assert result is False
        await engine.dispose()

    async def test_create_hypertable_disabled(self) -> None:
        """create_hypertable is a no-op when ENABLE_TIMESCALE is False."""
        engine = _build_engine("sqlite+aiosqlite:///:memory:")

        with patch("app.db.timescale.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(ENABLE_TIMESCALE=False)
            result = await create_hypertable(engine, "events")
            assert result is False

        await engine.dispose()

    async def test_create_hypertable_no_timescale_extension(self) -> None:
        """create_hypertable returns False when TimescaleDB not installed."""
        engine = _build_engine("sqlite+aiosqlite:///:memory:")

        with patch("app.db.timescale.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                ENABLE_TIMESCALE=True, is_postgres=False
            )
            result = await create_hypertable(engine, "events")
            assert result is False

        await engine.dispose()

    async def test_timescale_manager_not_available_on_sqlite(self) -> None:
        """TimescaleManager.is_available returns False on SQLite."""
        engine = _build_engine("sqlite+aiosqlite:///:memory:")
        manager = TimescaleManager(engine)

        result = await manager.is_available()
        assert result is False
        await engine.dispose()

    async def test_timescale_manager_initialize_hypertables(self) -> None:
        """TimescaleManager.initialize_hypertables returns all False on SQLite."""
        engine = _build_engine("sqlite+aiosqlite:///:memory:")
        manager = TimescaleManager(engine)

        with patch("app.db.timescale.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(ENABLE_TIMESCALE=False)
            results = await manager.initialize_hypertables()

        assert all(v is False for v in results.values())
        assert "events" in results
        assert "source_metrics" in results
        await engine.dispose()


# ---------------------------------------------------------------------------
# Feature Flags
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
class TestFeatureFlags:
    """Tests for feature flag defaults."""

    async def test_default_flags(self) -> None:
        """Default settings have correct feature flags."""
        settings = Settings()
        assert settings.ENABLE_TIMESCALE is False
        assert settings.ENABLE_METRICS is True
        assert settings.ENABLE_REPLAY is True

    async def test_pool_defaults(self) -> None:
        """Default pool settings are reasonable."""
        settings = Settings()
        assert settings.POOL_SIZE == 5
        assert settings.POOL_MAX_OVERFLOW == 10
