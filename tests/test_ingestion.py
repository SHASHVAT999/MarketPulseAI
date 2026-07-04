"""Tests for the ingestion service and pipeline integration."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.repositories.event_repository import EventRepository
from app.rss.rss_fetcher import (
    _process_source,
    persist_batch,
    persist_entry,
    run_pipeline,
)
from app.rss.rss_sources import RSSSource
from app.schemas.event import EventCreate
from app.services.ingestion_service import run_ingestion


def _make_source(**overrides: object) -> RSSSource:
    defaults = {
        "name": "TestSource",
        "url": "https://example.com/feed.xml",
        "country": "India",
        "category": "Government",
        "poll_interval_seconds": 300,
        "enabled": True,
    }
    defaults.update(overrides)
    return RSSSource(**defaults)  # type: ignore[arg-type]


SAMPLE_RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test Feed</title>
    <item>
      <title>Entry One</title>
      <link>https://example.com/1</link>
      <description>Summary one.</description>
      <pubDate>Mon, 15 Jan 2024 12:00:00 +0000</pubDate>
    </item>
    <item>
      <title>Entry Two</title>
      <link>https://example.com/2</link>
      <description>Summary two.</description>
      <pubDate>Tue, 16 Jan 2024 08:30:00 +0000</pubDate>
    </item>
  </channel>
</rss>
"""


@pytest.mark.asyncio
class TestPersistEntry:
    """Tests for persist_entry."""

    async def test_persist_entry_inserts(self, db_session) -> None:
        """persist_entry returns True when event is new."""
        from app.rss.rss_fetcher import generate_hash

        repo = EventRepository(db_session)
        event = EventCreate(
            title="Test",
            source="RBI",
            country="India",
            category="Central Bank",
            event_type="rss",
            event_hash=generate_hash("Test", None, "RBI"),
        )
        result = await persist_entry(event, repo)
        assert result is True

    async def test_persist_entry_rejects_duplicate(self, db_session) -> None:
        """persist_entry returns False for duplicate."""
        from app.rss.rss_fetcher import generate_hash

        repo = EventRepository(db_session)
        event = EventCreate(
            title="Dup",
            source="RBI",
            country="India",
            category="Central Bank",
            event_type="rss",
            event_hash=generate_hash("Dup", None, "RBI"),
        )
        await persist_entry(event, repo)
        await db_session.flush()
        result = await persist_entry(event, repo)
        assert result is False


@pytest.mark.asyncio
class TestPersistBatch:
    """Tests for persist_batch."""

    async def test_persist_batch_returns_counts(self, db_session) -> None:
        """persist_batch returns correct inserted and duplicate counts."""
        from app.rss.rss_fetcher import generate_hash

        repo = EventRepository(db_session)
        events = [
            EventCreate(
                title=f"Batch {i}",
                source="RBI",
                event_type="rss",
                event_hash=generate_hash(f"Batch {i}", None, "RBI"),
            )
            for i in range(3)
        ]
        inserted, duplicates, inserted_events = await persist_batch(events, repo)
        assert inserted == 3
        assert duplicates == 0


@pytest.mark.asyncio
class TestProcessSource:
    """Tests for _process_source."""

    async def test_process_source_success(self, db_session) -> None:
        """_process_source returns stats on successful fetch."""
        source = _make_source(name="TestRSS")
        mock_db_cm = AsyncMock()
        mock_db_cm.__aenter__ = AsyncMock(return_value=db_session)
        mock_db_cm.__aexit__ = AsyncMock(return_value=False)
        mock_session_factory = MagicMock(return_value=mock_db_cm)

        mock_response = AsyncMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.read = AsyncMock(return_value=SAMPLE_RSS)

        mock_cm = AsyncMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_response)
        mock_cm.__aexit__ = AsyncMock(return_value=False)

        mock_session = AsyncMock()
        mock_session.get = MagicMock(return_value=mock_cm)

        stats = await _process_source(source, mock_session, mock_session_factory)
        assert stats["source"] == "TestRSS"
        assert stats["entries_found"] == 2
        assert stats["inserted"] == 2
        assert stats["duplicates"] == 0
        assert "latency_ms" in stats

    async def test_process_source_handles_fetch_error(self, db_session) -> None:
        """_process_source catches fetch errors and records them in stats."""
        import aiohttp

        source = _make_source(name="FailSource")

        mock_db_cm = AsyncMock()
        mock_db_cm.__aenter__ = AsyncMock(return_value=db_session)
        mock_db_cm.__aexit__ = AsyncMock(return_value=False)
        mock_session_factory = MagicMock(return_value=mock_db_cm)

        mock_cm = AsyncMock()
        mock_cm.__aenter__ = AsyncMock(side_effect=aiohttp.ClientError("Boom"))
        mock_cm.__aexit__ = AsyncMock(return_value=False)

        mock_session = AsyncMock()
        mock_session.get = MagicMock(return_value=mock_cm)

        stats = await _process_source(source, mock_session, mock_session_factory)
        assert stats["source"] == "FailSource"
        assert int(stats.get("errors", 0)) >= 1


@pytest.mark.asyncio
class TestRunPipeline:
    """Tests for run_pipeline."""

    async def test_run_pipeline_multiple_sources(self, db_session) -> None:
        """run_pipeline processes multiple sources and returns per-source stats."""
        sources = [
            _make_source(name="Source1"),
            _make_source(name="Source2"),
        ]

        mock_db_cm = AsyncMock()
        mock_db_cm.__aenter__ = AsyncMock(return_value=db_session)
        mock_db_cm.__aexit__ = AsyncMock(return_value=False)
        mock_session_factory = MagicMock(return_value=mock_db_cm)

        mock_response = AsyncMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.read = AsyncMock(return_value=SAMPLE_RSS)

        mock_cm = AsyncMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_response)
        mock_cm.__aexit__ = AsyncMock(return_value=False)

        with patch("app.rss.rss_fetcher.aiohttp.ClientSession") as mock_session_cls:
            mock_session_instance = AsyncMock()
            mock_session_instance.get = MagicMock(return_value=mock_cm)
            mock_session_instance.__aenter__ = AsyncMock(
                return_value=mock_session_instance
            )
            mock_session_instance.__aexit__ = AsyncMock(return_value=False)
            mock_session_cls.return_value = mock_session_instance

            all_stats = await run_pipeline(sources, mock_session_factory)

        assert len(all_stats) == 2
        source_names = {s["source"] for s in all_stats}
        assert "Source1" in source_names
        assert "Source2" in source_names


@pytest.mark.asyncio
class TestIngestionService:
    """Tests for run_ingestion service function."""

    async def test_run_ingestion_no_sources(self, async_session_factory) -> None:
        """run_ingestion with empty sources returns empty list."""
        result = await run_ingestion(async_session_factory, sources=[])
        assert result == []

    async def test_run_ingestion_with_sources(self, async_session_factory) -> None:
        """run_ingestion processes provided sources."""
        sources = [_make_source(name="TestIngest")]

        mock_response = AsyncMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.read = AsyncMock(return_value=SAMPLE_RSS)

        mock_cm = AsyncMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_response)
        mock_cm.__aexit__ = AsyncMock(return_value=False)

        with patch("app.rss.rss_fetcher.aiohttp.ClientSession") as mock_session_cls:
            mock_session_instance = AsyncMock()
            mock_session_instance.get = MagicMock(return_value=mock_cm)
            mock_session_instance.__aenter__ = AsyncMock(
                return_value=mock_session_instance
            )
            mock_session_instance.__aexit__ = AsyncMock(return_value=False)
            mock_session_cls.return_value = mock_session_instance

            stats = await run_ingestion(async_session_factory, sources=sources)

        assert len(stats) == 1
        assert stats[0]["source"] == "TestIngest"
        assert stats[0]["inserted"] == 2
