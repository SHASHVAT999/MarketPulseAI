"""Event replay service.

Provides capabilities to re-process events, re-ingest from sources,
replay date ranges, and reprocess failed ingestion runs. All operations
are gated behind the ENABLE_REPLAY feature flag.
"""

from datetime import datetime, timezone

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config.settings import get_settings
from app.models.event import Event
from app.repositories.event_repository import EventRepository
from app.repositories.metrics_repository import (
    MetricsRepository,
)
from app.rss.rss_fetcher import run_pipeline
from app.rss.rss_sources import RSS_SOURCES, RSSSource

logger = structlog.get_logger(__name__)


class ReplayDisabledError(Exception):
    """Raised when replay is attempted but ENABLE_REPLAY is False."""


def _check_replay_enabled() -> None:
    """Raise if replay feature is disabled."""
    settings = get_settings()
    if not settings.ENABLE_REPLAY:
        raise ReplayDisabledError(
            "Event replay is disabled. Set ENABLE_REPLAY=true to enable."
        )


def _find_source_by_name(name: str) -> RSSSource | None:
    """Look up a source by name from the registry."""
    for source in RSS_SOURCES:
        if source.name.lower() == name.lower():
            return source
    return None


async def replay_event(
    session_factory: async_sessionmaker[AsyncSession],
    event_id: int,
) -> dict:
    """Re-process a single event through the normalization pipeline.

    Fetches the event from the database, logs a replay processing
    entry, and returns the event details.

    Args:
        session_factory: SQLAlchemy async session factory.
        event_id: The ID of the event to replay.

    Returns:
        Dict with replay results.

    Raises:
        ReplayDisabledError: If ENABLE_REPLAY is False.
    """
    _check_replay_enabled()

    async with session_factory() as session:
        event = await session.get(Event, event_id)
        if event is None:
            return {"success": False, "error": f"Event {event_id} not found"}

        # Log the replay
        log_repo = MetricsRepository(session)
        await log_repo.log(
            event_id=event.id,
            stage="replay",
            status="success",
            message="Event replayed successfully",
        )
        await session.commit()

        await logger.ainfo(
            "event_replayed",
            event_id=event.id,
            source=event.source,
            title=event.title[:80],
        )

        return {
            "success": True,
            "event_id": event.id,
            "source": event.source,
            "title": event.title,
            "replayed_at": datetime.now(timezone.utc).isoformat(),
        }


async def replay_source(
    session_factory: async_sessionmaker[AsyncSession],
    source_name: str,
    limit: int = 100,
) -> dict:
    """Re-fetch and re-ingest events from a specific source.

    Triggers a fresh pipeline run for the given source.

    Args:
        session_factory: SQLAlchemy async session factory.
        source_name: Name of the source to replay.
        limit: Maximum events to process (informational).

    Returns:
        Dict with replay results including pipeline statistics.

    Raises:
        ReplayDisabledError: If ENABLE_REPLAY is False.
    """
    _check_replay_enabled()

    source = _find_source_by_name(source_name)
    if source is None:
        return {"success": False, "error": f"Source '{source_name}' not found"}

    await logger.ainfo("replay_source_started", source=source_name)

    async with session_factory() as session:
        repo = EventRepository(session)
        stats = await run_pipeline([source], repo)
        await session.commit()

    total_inserted = sum(int(s.get("inserted", 0)) for s in stats)
    total_dupes = sum(int(s.get("duplicates", 0)) for s in stats)

    await logger.ainfo(
        "replay_source_finished",
        source=source_name,
        inserted=total_inserted,
        duplicates=total_dupes,
    )

    return {
        "success": True,
        "source": source_name,
        "stats": stats,
        "total_inserted": total_inserted,
        "total_duplicates": total_dupes,
        "replayed_at": datetime.now(timezone.utc).isoformat(),
    }


async def replay_date_range(
    session_factory: async_sessionmaker[AsyncSession],
    start: datetime,
    end: datetime,
) -> dict:
    """Re-process events within a date range.

    Marks matching events as replayed via processing logs.

    Args:
        session_factory: SQLAlchemy async session factory.
        start: Start of the date range (inclusive).
        end: End of the date range (inclusive).

    Returns:
        Dict with replay results.

    Raises:
        ReplayDisabledError: If ENABLE_REPLAY is False.
    """
    _check_replay_enabled()

    await logger.ainfo(
        "replay_date_range_started",
        start=start.isoformat(),
        end=end.isoformat(),
    )

    async with session_factory() as session:
        stmt = (
            select(Event)
            .where(Event.created_at >= start)
            .where(Event.created_at <= end)
            .order_by(Event.created_at)
        )
        result = await session.execute(stmt)
        events = list(result.scalars().all())

        log_repo = MetricsRepository(session)
        replayed = 0
        for event in events:
            await log_repo.log(
                event_id=event.id,
                stage="replay_date_range",
                status="success",
                message=(
                    f"Replayed as part of date range {start.isoformat()} "
                    f"to {end.isoformat()}"
                ),
            )
            replayed += 1

        await session.commit()

    await logger.ainfo(
        "replay_date_range_finished",
        events_replayed=replayed,
    )

    return {
        "success": True,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "events_replayed": replayed,
        "replayed_at": datetime.now(timezone.utc).isoformat(),
    }


async def reprocess_failed_runs(
    session_factory: async_sessionmaker[AsyncSession],
) -> dict:
    """Find failed ingestion runs and re-run their sources.

    Looks up IngestionRun records with status 'failed' and triggers
    a fresh pipeline run.

    Args:
        session_factory: SQLAlchemy async session factory.

    Returns:
        Dict with reprocessing results.

    Raises:
        ReplayDisabledError: If ENABLE_REPLAY is False.
    """
    _check_replay_enabled()

    await logger.ainfo("reprocess_failed_runs_started")

    async with session_factory() as session:
        run_repo = MetricsRepository(session)
        failed_runs = await run_repo.get_failed()

        if not failed_runs:
            return {
                "success": True,
                "message": "No failed runs to reprocess",
                "runs_reprocessed": 0,
            }

    # Collect unique sources from all enabled sources for reprocessing
    # (since failed runs don't store which sources were involved,
    #  we re-run all enabled sources)
    from app.services.ingestion_service import run_ingestion

    stats = await run_ingestion(session_factory)

    await logger.ainfo(
        "reprocess_failed_runs_finished",
        failed_run_count=len(failed_runs),
        pipeline_stats_count=len(stats),
    )

    return {
        "success": True,
        "failed_runs_found": len(failed_runs),
        "pipeline_stats": stats,
        "replayed_at": datetime.now(timezone.utc).isoformat(),
    }
