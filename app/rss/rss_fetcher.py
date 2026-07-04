"""Async RSS feed fetcher with retry logic and deduplication.

This module implements the full ingestion pipeline:
fetch → parse → normalize → hash → persist.
"""

import hashlib
import json
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Any

import aiohttp
import feedparser  # type: ignore[import-untyped]
import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config.settings import get_settings
from app.repositories.event_repository import EventRepository
from app.rss.rss_sources import RSSSource
from app.schemas.event import EventCreate

logger = structlog.get_logger(__name__)


# ---------------------------------------------------------------------------
# Fetch
# ---------------------------------------------------------------------------


@retry(
    stop=stop_after_attempt(get_settings().MAX_RETRIES),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    retry=retry_if_exception_type((aiohttp.ClientError, TimeoutError)),
    reraise=True,
)
async def fetch_feed(
    source: RSSSource,
    http_session: aiohttp.ClientSession,
) -> bytes:
    """Fetch raw feed content from a source URL.

    Uses aiohttp with configurable timeout and tenacity retry
    with exponential backoff.

    Args:
        source: The RSS source configuration.
        http_session: An active aiohttp client session.

    Returns:
        Raw bytes of the HTTP response body.

    Raises:
        aiohttp.ClientError: On unrecoverable HTTP errors after retries.
        TimeoutError: On timeout after retries.
    """
    settings = get_settings()
    timeout = aiohttp.ClientTimeout(total=settings.REQUEST_TIMEOUT)
    async with http_session.get(source.url, timeout=timeout) as response:
        response.raise_for_status()
        return await response.read()


# ---------------------------------------------------------------------------
# Parse
# ---------------------------------------------------------------------------


def parse_feed(raw_bytes: bytes) -> list[dict[str, Any]]:
    """Parse raw feed bytes into a list of entry dicts.

    Args:
        raw_bytes: The raw XML/RSS content.

    Returns:
        List of feedparser entry dictionaries.
    """
    feed = feedparser.parse(raw_bytes)
    return list(feed.entries)


# ---------------------------------------------------------------------------
# Normalize
# ---------------------------------------------------------------------------


def _parse_published_date(entry: dict[str, Any]) -> datetime | None:
    """Extract and parse the publication date from a feed entry.

    Args:
        entry: A feedparser entry dict.

    Returns:
        A timezone-aware datetime, or None if parsing fails.
    """
    date_str = entry.get("published") or entry.get("updated")
    if not date_str or not isinstance(date_str, str):
        return None
    try:
        return parsedate_to_datetime(date_str)
    except (ValueError, TypeError):
        try:
            # Fallback: ISO 8601
            return datetime.fromisoformat(date_str)
        except (ValueError, TypeError):
            return None


def _extract_content(entry: dict[str, Any]) -> str | None:
    """Extract full content from a feed entry if available.

    Args:
        entry: A feedparser entry dict.

    Returns:
        The content string, or None.
    """
    content_list = entry.get("content")
    if isinstance(content_list, list) and len(content_list) > 0:
        first = content_list[0]
        if isinstance(first, dict):
            value = first.get("value")
            if isinstance(value, str):
                return value
    return None


def normalize_entry(
    entry: dict[str, Any],
    source: RSSSource,
) -> EventCreate:
    """Map a feedparser entry to an EventCreate schema.

    Args:
        entry: A single feedparser entry dict.
        source: The RSS source this entry came from.

    Returns:
        A validated EventCreate Pydantic model.
    """
    title = str(entry.get("title", "Untitled"))
    published_at = _parse_published_date(entry)

    return EventCreate(
        title=title,
        summary=str(entry.get("summary", "")) or None,
        content=_extract_content(entry),
        link=str(entry.get("link", "")) or None,
        source=source.name,
        country=source.country,
        category=source.category,
        published_at=published_at,
        event_type="rss",
        raw_payload=json.dumps(entry, default=str),
        event_hash=generate_hash(title, published_at, source.name),
    )


# ---------------------------------------------------------------------------
# Hash
# ---------------------------------------------------------------------------


def generate_hash(
    title: str,
    published_at: datetime | None,
    source: str,
) -> str:
    """Generate a SHA-256 hash from title + published_at + source.

    This deterministic hash is used for deduplication.

    Args:
        title: The event title.
        published_at: The publication datetime (may be None).
        source: The source name string.

    Returns:
        A 64-character lowercase hex SHA-256 digest.
    """
    pub_str = published_at.isoformat() if published_at else ""
    raw = f"{title}|{pub_str}|{source}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Persist
# ---------------------------------------------------------------------------


async def persist_entry(
    event: EventCreate,
    repo: EventRepository,
) -> bool:
    """Persist a single event, returning True if inserted.

    Args:
        event: The validated event data.
        repo: The event repository instance.

    Returns:
        True if the event was inserted, False if it was a duplicate.
    """
    result = await repo.create(event)
    return result is not None


async def persist_batch(
    events: list[EventCreate],
    repo: EventRepository,
) -> tuple[int, int, list[Any]]:
    """Persist a batch of events, skipping duplicates.

    Args:
        events: List of validated event data objects.
        repo: The event repository instance.

    Returns:
        Tuple of (inserted_count, duplicate_count, inserted_events).
    """
    return await repo.bulk_create(events)


# ---------------------------------------------------------------------------
# Pipeline orchestration
# ---------------------------------------------------------------------------


async def _process_source(
    source: RSSSource,
    http_session: aiohttp.ClientSession,
    session_factory: Any,
) -> dict[str, Any]:
    """Fetch, parse, normalize, and persist events from a single source.

    Args:
        source: The RSS source to process.
        http_session: An active aiohttp client session.
        session_factory: Async session factory for DB operations.

    Returns:
        A dict with processing statistics.
    """
    start = time.monotonic()
    stats: dict[str, Any] = {
        "source": source.name,
        "entries_found": 0,
        "inserted": 0,
        "duplicates": 0,
        "errors": 0,
    }

    try:
        raw_bytes = await fetch_feed(source, http_session)
        entries = parse_feed(raw_bytes)
        stats["entries_found"] = len(entries)

        normalized: list[EventCreate] = []
        for entry in entries:
            try:
                normalized.append(normalize_entry(entry, source))
            except Exception as exc:
                stats["errors"] = int(stats.get("errors", 0)) + 1  # type: ignore[arg-type]
                await logger.awarning(
                    "normalization_error",
                    source=source.name,
                    error=str(exc),
                )

        if normalized:
            async with session_factory() as session:
                repo = EventRepository(session)
                inserted, duplicates, inserted_events = await persist_batch(
                    normalized, repo
                )
                await session.commit()
            stats["inserted"] = inserted
            stats["duplicates"] = duplicates
            stats["inserted_event_ids"] = [e.id for e in inserted_events]

    except Exception as exc:
        stats["errors"] = int(stats.get("errors", 0)) + 1  # type: ignore[arg-type]
        await logger.aerror(
            "source_fetch_error",
            source=source.name,
            error=str(exc),
        )

    elapsed_ms = round((time.monotonic() - start) * 1000, 2)
    stats["latency_ms"] = elapsed_ms

    await logger.ainfo("source_processed", **{k: v for k, v in stats.items()})
    return stats


async def run_pipeline(
    sources: list[RSSSource],
    session_factory: Any,
) -> list[dict[str, Any]]:
    """Run the full ingestion pipeline across all provided sources.

    Sources are fetched in parallel. A failure in one source does NOT
    terminate the pipeline for other sources.

    Args:
        sources: List of RSS sources to process.
        session_factory: The event repository instance.

    Returns:
        A list of per-source statistics dicts.
    """
    import asyncio

    all_stats: list[dict[str, Any]] = []

    async with aiohttp.ClientSession() as http_session:
        tasks = [
            _process_source(source, http_session, session_factory) for source in sources
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for i, result in enumerate(results):
            if isinstance(result, BaseException):
                source_name = sources[i].name
                await logger.aerror(
                    "pipeline_source_error",
                    source=source_name,
                    error=str(result),
                )
                all_stats.append(
                    {
                        "source": source_name,
                        "entries_found": 0,
                        "inserted": 0,
                        "duplicates": 0,
                        "errors": 1,
                        "latency_ms": 0,
                    }
                )
            else:
                all_stats.append(result)

    total_inserted = sum(int(s.get("inserted", 0)) for s in all_stats)
    total_dupes = sum(int(s.get("duplicates", 0)) for s in all_stats)
    total_errors = sum(int(s.get("errors", 0)) for s in all_stats)

    await logger.ainfo(
        "pipeline_complete",
        sources_processed=len(all_stats),
        total_inserted=total_inserted,
        total_duplicates=total_dupes,
        total_errors=total_errors,
    )

    return all_stats
