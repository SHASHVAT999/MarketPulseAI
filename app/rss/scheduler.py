"""APScheduler-based background scheduler for RSS ingestion.

Each RSS source is registered as an independent job with its own
poll interval.
"""

import structlog
from apscheduler.schedulers.asyncio import (
    AsyncIOScheduler,  # type: ignore[import-untyped]
)
from apscheduler.triggers.interval import (
    IntervalTrigger,  # type: ignore[import-untyped]
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.rss.rss_sources import RSSSource, get_enabled_sources
from app.services.ingestion_service import run_ingestion

logger = structlog.get_logger(__name__)

_scheduler: AsyncIOScheduler | None = None


def _get_scheduler() -> AsyncIOScheduler:
    """Return the global scheduler instance, creating if needed."""
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler()
    return _scheduler


async def _run_source_job(
    source: RSSSource,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Job function executed by the scheduler for a single source.

    Args:
        source: The RSS source to fetch.
        session_factory: SQLAlchemy async session factory.
    """
    try:
        await run_ingestion(session_factory, sources=[source])
    except Exception as exc:
        await logger.aerror(
            "scheduler_job_error",
            source=source.name,
            error=str(exc),
        )


def register_source(
    source: RSSSource,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Register a single RSS source as a scheduled job.

    Args:
        source: The RSS source configuration.
        session_factory: SQLAlchemy async session factory.
    """
    scheduler = _get_scheduler()
    job_id = f"rss_{source.name.lower().replace(' ', '_')}"

    scheduler.add_job(
        _run_source_job,
        trigger=IntervalTrigger(seconds=source.poll_interval_seconds),
        id=job_id,
        name=f"RSS: {source.name}",
        kwargs={"source": source, "session_factory": session_factory},
        replace_existing=True,
    )

    logger.info(
        "job_registered",
        source=source.name,
        interval_seconds=source.poll_interval_seconds,
        job_id=job_id,
    )


def register_jobs(
    session_factory: async_sessionmaker[AsyncSession],
    sources: list[RSSSource] | None = None,
) -> None:
    """Register all enabled sources as scheduled jobs.

    Args:
        session_factory: SQLAlchemy async session factory.
        sources: Optional list of sources. Defaults to all enabled.
    """
    active_sources = sources or get_enabled_sources()

    for source in active_sources:
        register_source(source, session_factory)

    logger.info(
        "all_jobs_registered",
        count=len(active_sources),
    )


def start_scheduler(
    session_factory: async_sessionmaker[AsyncSession],
    sources: list[RSSSource] | None = None,
) -> AsyncIOScheduler:
    """Initialize, register jobs, and start the scheduler.

    Args:
        session_factory: SQLAlchemy async session factory.
        sources: Optional list of sources. Defaults to all enabled.

    Returns:
        The running AsyncIOScheduler instance.
    """
    scheduler = _get_scheduler()
    register_jobs(session_factory, sources)
    scheduler.start()
    logger.info("scheduler_started")
    return scheduler


def stop_scheduler() -> None:
    """Gracefully shut down the scheduler."""
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("scheduler_stopped")
    _scheduler = None
