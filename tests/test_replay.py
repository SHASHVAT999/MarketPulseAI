"""Tests for the event replay service."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.event import Event
from app.services.replay_service import (
    ReplayDisabledError,
    replay_date_range,
    replay_event,
    replay_source,
    reprocess_failed_runs,
)

SAMPLE_RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test Feed</title>
    <item>
      <title>Replay Entry One</title>
      <link>https://example.com/replay1</link>
      <description>Replay summary.</description>
      <pubDate>Mon, 15 Jan 2024 12:00:00 +0000</pubDate>
    </item>
  </channel>
</rss>
"""


@pytest.mark.asyncio
class TestReplayEvent:
    """Tests for replay_event."""

    async def _seed_event(self, db_session) -> Event:
        """Insert a test event."""
        event = Event(
            title="Replayable Event",
            source="RBI",
            country="India",
            category="Central Bank",
            event_hash="r" * 64,
            fetched_at=datetime.now(timezone.utc),
            event_type="rss",
        )
        db_session.add(event)
        await db_session.commit()
        return event

    async def test_replay_event_success(
        self, async_session_factory, db_session
    ) -> None:
        """replay_event replays a valid event."""
        event = await self._seed_event(db_session)

        result = await replay_event(async_session_factory, event.id)
        assert result["success"] is True
        assert result["event_id"] == event.id

    async def test_replay_event_not_found(self, async_session_factory) -> None:
        """replay_event returns error for non-existent event."""
        result = await replay_event(async_session_factory, 99999)
        assert result["success"] is False
        assert "not found" in result["error"]


@pytest.mark.asyncio
class TestReplaySource:
    """Tests for replay_source."""

    async def test_replay_source_success(self, async_session_factory) -> None:
        """replay_source re-ingests from a known source."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.read = AsyncMock(return_value=SAMPLE_RSS)

        mock_cm = AsyncMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_response)
        mock_cm.__aexit__ = AsyncMock(return_value=False)

        with patch("app.rss.rss_fetcher.aiohttp.ClientSession") as mock_session_cls:
            mock_instance = AsyncMock()
            mock_instance.get = MagicMock(return_value=mock_cm)
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=False)
            mock_session_cls.return_value = mock_instance

            result = await replay_source(async_session_factory, "RBI")

        assert result["success"] is True
        assert result["source"] == "RBI"

    async def test_replay_source_not_found(self, async_session_factory) -> None:
        """replay_source returns error for unknown source."""
        result = await replay_source(async_session_factory, "NonExistentSource")
        assert result["success"] is False
        assert "not found" in result["error"]


@pytest.mark.asyncio
class TestReplayDateRange:
    """Tests for replay_date_range."""

    async def _seed_events(self, db_session, count: int = 3) -> None:
        """Insert test events."""
        for i in range(count):
            event = Event(
                title=f"Date Range Event {i}",
                source="RBI",
                event_hash=f"{'d' * 60}{i:04d}",
                fetched_at=datetime.now(timezone.utc),
                event_type="rss",
            )
            db_session.add(event)
        await db_session.commit()

    async def test_replay_date_range(self, async_session_factory, db_session) -> None:
        """replay_date_range processes events in range."""
        await self._seed_events(db_session, count=3)

        start = datetime.now(timezone.utc) - timedelta(hours=1)
        end = datetime.now(timezone.utc) + timedelta(hours=1)

        result = await replay_date_range(async_session_factory, start, end)
        assert result["success"] is True
        assert result["events_replayed"] == 3

    async def test_replay_date_range_empty(self, async_session_factory) -> None:
        """replay_date_range with no matching events."""
        start = datetime(2020, 1, 1, tzinfo=timezone.utc)
        end = datetime(2020, 1, 2, tzinfo=timezone.utc)

        result = await replay_date_range(async_session_factory, start, end)
        assert result["success"] is True
        assert result["events_replayed"] == 0


@pytest.mark.asyncio
class TestReprocessFailed:
    """Tests for reprocess_failed_runs."""

    async def test_no_failed_runs(self, async_session_factory) -> None:
        """reprocess_failed_runs with no failures returns early."""
        result = await reprocess_failed_runs(async_session_factory)
        assert result["success"] is True
        assert result["runs_reprocessed"] == 0


@pytest.mark.asyncio
class TestReplayDisabled:
    """Tests for replay when disabled."""

    async def test_replay_event_disabled(self, async_session_factory) -> None:
        """replay_event raises when ENABLE_REPLAY is False."""
        with patch("app.services.replay_service.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(ENABLE_REPLAY=False)
            with pytest.raises(ReplayDisabledError):
                await replay_event(async_session_factory, 1)

    async def test_replay_source_disabled(self, async_session_factory) -> None:
        """replay_source raises when ENABLE_REPLAY is False."""
        with patch("app.services.replay_service.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(ENABLE_REPLAY=False)
            with pytest.raises(ReplayDisabledError):
                await replay_source(async_session_factory, "RBI")

    async def test_replay_date_range_disabled(self, async_session_factory) -> None:
        """replay_date_range raises when ENABLE_REPLAY is False."""
        with patch("app.services.replay_service.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(ENABLE_REPLAY=False)
            with pytest.raises(ReplayDisabledError):
                await replay_date_range(
                    async_session_factory,
                    datetime.now(timezone.utc),
                    datetime.now(timezone.utc),
                )
