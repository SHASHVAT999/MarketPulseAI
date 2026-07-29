"""FastAPI application entry point with lifespan management."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routers import admin, events, health, intelligence, search, sources
from app.core.config.settings import get_settings
from app.db.base import close_db, get_session_factory, init_db
from app.models import Base
from app.rss.scheduler import start_scheduler, stop_scheduler
from app.utils.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown.

    Startup:
        1. Configure structured logging.
        2. Initialize the database engine.
        3. Create tables if they don't exist.
        4. Start the RSS ingestion scheduler.

    Shutdown:
        1. Stop the scheduler.
        2. Close the database engine.
    """
    settings = get_settings()

    # --- Startup ---
    setup_logging(settings.LOG_LEVEL)
    await init_db(settings.effective_database_url)

    # Create tables (for development; Alembic handles migrations in prod)
    from app.db.base import _engine

    if _engine is not None:
        async with _engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    # Validation checks
    import spacy.util

    if not spacy.util.is_package("en_core_web_sm"):
        raise RuntimeError(
            "spaCy model 'en_core_web_sm' is not installed. Please run: python -m spacy download en_core_web_sm"  # noqa: E501
        )

    if settings.ENABLE_AI:
        if settings.ENABLE_GROQ and not settings.GROQ_API_KEY:
            raise RuntimeError("GROQ_API_KEY is required when ENABLE_GROQ is True")
        if settings.ENABLE_GEMINI and not settings.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is required when ENABLE_GEMINI is True")

    from app.rss.rss_sources import get_enabled_sources

    if not get_enabled_sources():
        raise RuntimeError("No RSS sources are enabled in configuration.")

    session_factory = get_session_factory()

    # Seed initial admin
    async with session_factory() as session:
        import structlog
        from sqlalchemy import select

        from app.core.security import get_password_hash
        from app.models.admin_user import AdminUser

        result = await session.execute(
            select(AdminUser).where(AdminUser.username == settings.INITIAL_ADMIN_USER)
        )
        if not result.scalars().first():
            structlog.get_logger(__name__).info(
                "creating_initial_admin_user", username=settings.INITIAL_ADMIN_USER
            )
            admin = AdminUser(
                username=settings.INITIAL_ADMIN_USER,
                hashed_password=get_password_hash(settings.INITIAL_ADMIN_PASSWORD),
                role="ADMIN",
            )
            session.add(admin)
            await session.commit()

    start_scheduler(session_factory)

    yield

    # --- Shutdown ---
    stop_scheduler()
    await close_db()


app = FastAPI(
    title="MarketPulse AI",
    description="MarketPulse AI API Documentation",
    version="0.2.0",
    lifespan=lifespan,
)

# Register routers
app.include_router(health.router)
app.include_router(events.router)
app.include_router(sources.router)
app.include_router(intelligence.router)
app.include_router(search.router)
app.include_router(admin.router)
