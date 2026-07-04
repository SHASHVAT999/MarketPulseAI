"""Tests for the APScheduler integration."""

import pytest

from app.rss.rss_sources import RSSSource
from app.rss.scheduler import (
    _get_scheduler,
    register_jobs,
    register_source,
    start_scheduler,
    stop_scheduler,
)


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


@pytest.mark.asyncio
class TestScheduler:
    """Test scheduler startup, registration, and shutdown."""

    def setup_method(self) -> None:
        """Reset global scheduler state before each test."""
        import app.rss.scheduler as sched_mod

        sched_mod._scheduler = None

    def teardown_method(self) -> None:
        """Stop scheduler if running."""
        try:
            stop_scheduler()
        except Exception:
            pass

    async def test_get_scheduler_creates_instance(self) -> None:
        """_get_scheduler() creates a new scheduler if none exists."""
        scheduler = _get_scheduler()
        assert scheduler is not None

    async def test_get_scheduler_returns_same_instance(self) -> None:
        """_get_scheduler() returns the same singleton."""
        s1 = _get_scheduler()
        s2 = _get_scheduler()
        assert s1 is s2

    async def test_register_source_adds_job(self, async_session_factory) -> None:
        """register_source() adds a job to the scheduler."""
        source = _make_source(name="RBI", poll_interval_seconds=60)
        register_source(source, async_session_factory)

        scheduler = _get_scheduler()
        jobs = scheduler.get_jobs()
        assert len(jobs) == 1
        assert jobs[0].name == "RSS: RBI"

    async def test_register_jobs_adds_multiple(self, async_session_factory) -> None:
        """register_jobs() registers all provided sources."""
        sources = [
            _make_source(name="RBI"),
            _make_source(name="SEBI"),
        ]
        register_jobs(async_session_factory, sources=sources)

        scheduler = _get_scheduler()
        jobs = scheduler.get_jobs()
        assert len(jobs) == 2

    async def test_start_and_stop(self, async_session_factory) -> None:
        """start_scheduler() and stop_scheduler() run without error."""
        sources = [_make_source(name="RBI")]
        scheduler = start_scheduler(async_session_factory, sources=sources)
        assert scheduler.running is True

        stop_scheduler()
        # After stop, _scheduler should be None
        import app.rss.scheduler as sched_mod

        assert sched_mod._scheduler is None

    async def test_stop_when_not_started(self) -> None:
        """stop_scheduler() is safe to call when scheduler is None."""
        stop_scheduler()  # Should not raise
