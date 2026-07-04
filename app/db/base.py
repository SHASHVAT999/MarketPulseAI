"""Async SQLAlchemy database engine and session management.

Supports both SQLite (aiosqlite) and PostgreSQL (asyncpg) backends,
selected via the DATABASE_TYPE setting.
"""

from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config.settings import get_settings

# ---------------------------------------------------------------------------
# Module-level engine & session factory (initialized lazily via init_db)
# ---------------------------------------------------------------------------
_engine: AsyncEngine | None = None
_async_session_factory: async_sessionmaker[AsyncSession] | None = None


def _build_engine(database_url: str) -> AsyncEngine:
    """Create an async SQLAlchemy engine for the given URL.

    Applies dialect-specific configuration:
    - SQLite: check_same_thread=False
    - PostgreSQL: connection pooling with pool_size, max_overflow, pool_pre_ping
    """
    settings = get_settings()
    connect_args: dict[str, Any] = {}
    kwargs: dict[str, Any] = {"echo": False}

    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        kwargs["connect_args"] = connect_args
    elif database_url.startswith("postgresql"):
        kwargs["pool_size"] = settings.POOL_SIZE
        kwargs["max_overflow"] = settings.POOL_MAX_OVERFLOW
        kwargs["pool_pre_ping"] = True
        kwargs["pool_recycle"] = 3600

    return create_async_engine(database_url, **kwargs)  # type: ignore[arg-type]


async def init_db(database_url: str | None = None) -> None:
    """Initialize the database engine and ensure the data directory exists.

    Args:
        database_url: Override for the database URL. If not provided,
                      uses the effective_database_url from settings.
    """
    global _engine, _async_session_factory

    settings = get_settings()
    url = database_url or settings.effective_database_url
    _engine = _build_engine(url)
    _async_session_factory = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    # Ensure the data/ directory exists for SQLite
    if url.startswith("sqlite"):
        db_path = settings.db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)


async def close_db() -> None:
    """Dispose of the database engine."""
    global _engine, _async_session_factory
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _async_session_factory = None


def get_engine() -> AsyncEngine:
    """Return the current engine instance.

    Raises:
        RuntimeError: If init_db() has not been called yet.
    """
    if _engine is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return the current session factory.

    Raises:
        RuntimeError: If init_db() has not been called yet.
    """
    if _async_session_factory is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    return _async_session_factory


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields an async database session."""
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
