"""Tests for retry logic using tenacity."""

from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest

from app.rss.rss_fetcher import fetch_feed
from app.rss.rss_sources import RSSSource


def _make_source() -> RSSSource:
    return RSSSource(
        name="TestRetry",
        url="https://example.com/retry-feed.xml",
        country="India",
        category="Government",
        poll_interval_seconds=300,
        enabled=True,
    )


def _make_mock_session_success() -> aiohttp.ClientSession:
    """Build a mock aiohttp session that returns successfully."""
    mock_response = AsyncMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.read = AsyncMock(return_value=b"<rss>content</rss>")

    mock_cm = AsyncMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_response)
    mock_cm.__aexit__ = AsyncMock(return_value=False)

    mock_session = AsyncMock(spec=aiohttp.ClientSession)
    mock_session.get = MagicMock(return_value=mock_cm)
    return mock_session


@pytest.mark.asyncio
class TestRetryLogic:
    """Verify tenacity retry behavior on the fetch_feed function."""

    async def test_successful_fetch_no_retry(self) -> None:
        """A successful fetch should not retry."""
        source = _make_source()
        mock_session = _make_mock_session_success()

        result = await fetch_feed(source, mock_session)
        assert result == b"<rss>content</rss>"
        # get() should have been called exactly once
        assert mock_session.get.call_count == 1  # type: ignore[attr-defined]

    async def test_retries_on_client_error(self) -> None:
        """fetch_feed retries on aiohttp.ClientError."""
        source = _make_source()
        call_count = 0

        async def mock_read() -> bytes:
            return b"<rss>ok</rss>"

        def mock_get(*args, **kwargs):  # type: ignore[no-untyped-def]
            nonlocal call_count
            call_count += 1
            cm = AsyncMock()
            if call_count < 3:
                cm.__aenter__ = AsyncMock(
                    side_effect=aiohttp.ClientError("Connection failed")
                )
            else:
                resp = AsyncMock()
                resp.raise_for_status = MagicMock()
                resp.read = mock_read
                cm.__aenter__ = AsyncMock(return_value=resp)
            cm.__aexit__ = AsyncMock(return_value=False)
            return cm

        mock_session = AsyncMock(spec=aiohttp.ClientSession)
        mock_session.get = mock_get

        result = await fetch_feed(source, mock_session)
        assert result == b"<rss>ok</rss>"
        assert call_count == 3  # 2 failures + 1 success

    async def test_gives_up_after_max_retries(self) -> None:
        """fetch_feed raises after exhausting retries."""
        source = _make_source()

        def mock_get(*args, **kwargs):  # type: ignore[no-untyped-def]
            cm = AsyncMock()
            cm.__aenter__ = AsyncMock(side_effect=aiohttp.ClientError("Always fails"))
            cm.__aexit__ = AsyncMock(return_value=False)
            return cm

        mock_session = AsyncMock(spec=aiohttp.ClientSession)
        mock_session.get = mock_get

        with pytest.raises(aiohttp.ClientError):
            await fetch_feed(source, mock_session)
