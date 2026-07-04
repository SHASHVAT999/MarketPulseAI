"""Tests for source metrics, ingestion runs, and metrics service."""

from datetime import datetime, timezone

import pytest

from app.models.event import Event, SourceMetric
from app.repositories.metrics_repository import (
    MetricsRepository,
)

# ---------------------------------------------------------------------------
# MetricsRepository
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
class TestMetricsRepository:
    """Tests for MetricsRepository."""

    async def test_get_or_create_new(self, db_session) -> None:
        """get_or_create creates a new record when none exists."""
        repo = MetricsRepository(db_session)
        metric = await repo.get_or_create("TestSource")
        assert metric is not None
        assert metric.source == "TestSource"
        assert metric.success_count == 0
        assert metric.failure_count == 0

    async def test_get_or_create_existing(self, db_session) -> None:
        """get_or_create returns existing record."""
        repo = MetricsRepository(db_session)
        m1 = await repo.get_or_create("TestSource")
        m1.success_count = 5
        await db_session.flush()

        m2 = await repo.get_or_create("TestSource")
        assert m2.id == m1.id
        assert m2.success_count == 5

    async def test_record_success(self, db_session) -> None:
        """record_success increments counters and updates latency."""
        repo = MetricsRepository(db_session)
        metric = await repo.record_success("RBI", latency_ms=150.0, duplicates=2)

        assert metric.success_count == 1
        assert metric.duplicate_count == 2
        assert metric.average_latency_ms == 150.0
        assert metric.consecutive_failures == 0
        assert metric.last_success is not None
        assert metric.uptime_percentage == 100.0

    async def test_record_success_updates_average(self, db_session) -> None:
        """record_success computes running average latency."""
        repo = MetricsRepository(db_session)
        await repo.record_success("RBI", latency_ms=100.0)
        metric = await repo.record_success("RBI", latency_ms=200.0)

        # Average of 100 and 200 = 150
        assert 145.0 <= metric.average_latency_ms <= 155.0

    async def test_record_failure(self, db_session) -> None:
        """record_failure increments failure counters."""
        repo = MetricsRepository(db_session)
        metric = await repo.record_failure("SEBI", error_message="Timeout")

        assert metric.failure_count == 1
        assert metric.consecutive_failures == 1
        assert metric.last_failure is not None
        assert metric.uptime_percentage == 0.0

    async def test_consecutive_failures(self, db_session) -> None:
        """Consecutive failures accumulate correctly."""
        repo = MetricsRepository(db_session)
        await repo.record_failure("SEBI")
        await repo.record_failure("SEBI")
        metric = await repo.record_failure("SEBI")

        assert metric.consecutive_failures == 3

    async def test_success_resets_consecutive_failures(self, db_session) -> None:
        """A successful run resets the consecutive failure counter."""
        repo = MetricsRepository(db_session)
        await repo.record_failure("SEBI")
        await repo.record_failure("SEBI")
        metric = await repo.record_success("SEBI", latency_ms=100.0)

        assert metric.consecutive_failures == 0

    async def test_get_all(self, db_session) -> None:
        """get_all returns all source metrics."""
        repo = MetricsRepository(db_session)
        await repo.get_or_create("Source1")
        await repo.get_or_create("Source2")

        all_metrics = await repo.get_all()
        names = {m.source for m in all_metrics}
        assert "Source1" in names
        assert "Source2" in names

    async def test_get_by_source(self, db_session) -> None:
        """get_by_source returns the correct metric."""
        repo = MetricsRepository(db_session)
        await repo.get_or_create("RBI")

        metric = await repo.get_by_source("RBI")
        assert metric is not None
        assert metric.source == "RBI"

    async def test_get_by_source_not_found(self, db_session) -> None:
        """get_by_source returns None for unknown sources."""
        repo = MetricsRepository(db_session)
        metric = await repo.get_by_source("NonExistent")
        assert metric is None

    async def test_reset(self, db_session) -> None:
        """reset clears all counters."""
        repo = MetricsRepository(db_session)
        await repo.record_success("RBI", latency_ms=100.0, duplicates=5)
        await repo.record_failure("RBI")

        metric = await repo.reset("RBI")
        assert metric is not None
        assert metric.success_count == 0
        assert metric.failure_count == 0
        assert metric.duplicate_count == 0
        assert metric.average_latency_ms == 0.0
        assert metric.uptime_percentage == 100.0

    async def test_start_run(self, db_session) -> None:
        """start_run creates a run with status 'running'."""
        repo = MetricsRepository(db_session)
        run = await repo.start_run(sources_polled=3)

        assert run.id is not None
        assert run.status == "running"
        assert run.sources_polled == 3
        assert run.started_at is not None

    async def test_finish_run(self, db_session) -> None:
        """finish_run updates stats and sets status."""
        repo = MetricsRepository(db_session)
        run = await repo.start_run(sources_polled=3)

        finished = await repo.finish_run(
            run.id,
            sources_failed=1,
            events_found=50,
            events_inserted=40,
            duplicates=10,
            errors=1,
            status="completed",
        )

        assert finished is not None
        assert finished.status == "completed"
        assert finished.events_found == 50
        assert finished.events_inserted == 40
        assert finished.duplicates == 10
        assert finished.finished_at is not None
        assert finished.duration_ms is not None

    async def test_get_recent(self, db_session) -> None:
        """get_recent returns runs in descending order."""
        repo = MetricsRepository(db_session)
        await repo.start_run(sources_polled=1)
        await repo.start_run(sources_polled=2)
        await repo.start_run(sources_polled=3)

        recent = await repo.get_recent(limit=2)
        assert len(recent) == 2
        assert recent[0].sources_polled == 3  # most recent first

    async def test_get_failed(self, db_session) -> None:
        """get_failed returns only failed runs."""
        repo = MetricsRepository(db_session)
        run1 = await repo.start_run(sources_polled=1)
        run2 = await repo.start_run(sources_polled=2)

        await repo.finish_run(run1.id, status="completed")
        await repo.finish_run(run2.id, status="failed")

        failed = await repo.get_failed()
        assert len(failed) == 1
        assert failed[0].status == "failed"

    async def test_count(self, db_session) -> None:
        """count returns total number of runs."""
        repo = MetricsRepository(db_session)
        await repo.start_run(sources_polled=1)
        await repo.start_run(sources_polled=2)

        total = await repo.count()
        assert total == 2

    async def _seed_event(self, db_session) -> Event:
        """Insert a test event."""
        event = Event(
            title="Test Event",
            source="RBI",
            country="India",
            category="Central Bank",
            event_hash="a" * 64,
            fetched_at=datetime.now(timezone.utc),
            event_type="rss",
        )
        db_session.add(event)
        await db_session.flush()
        return event

    async def test_log_creates_entry(self, db_session) -> None:
        """log creates a processing log entry."""
        event = await self._seed_event(db_session)
        repo = MetricsRepository(db_session)

        entry = await repo.log(
            event_id=event.id,
            stage="normalize",
            status="success",
            message="Normalized successfully",
        )

        assert entry.id is not None
        assert entry.event_id == event.id
        assert entry.stage == "normalize"
        assert entry.status == "success"

    async def test_get_logs_for_event(self, db_session) -> None:
        """get_logs_for_event returns all logs for an event."""
        event = await self._seed_event(db_session)
        repo = MetricsRepository(db_session)

        await repo.log(event.id, "fetch", "success")
        await repo.log(event.id, "normalize", "success")
        await repo.log(event.id, "persist", "success")

        logs = await repo.get_logs_for_event(event.id)
        assert len(logs) == 3
        stages = [log_entry.stage for log_entry in logs]
        assert "fetch" in stages
        assert "normalize" in stages
        assert "persist" in stages

    async def _seed_events(self, db_session, count: int = 5) -> None:
        """Insert test events."""
        for i in range(count):
            event = Event(
                title=f"Metrics Event {i}",
                source="RBI",
                country="India",
                event_hash=f"{'b' * 60}{i:04d}",
                fetched_at=datetime.now(timezone.utc),
                event_type="rss",
            )
            db_session.add(event)
        await db_session.flush()

    async def test_get_events_per_hour(self, db_session) -> None:
        """get_events_per_hour returns hourly counts."""
        await self._seed_events(db_session, count=3)
        svc = MetricsRepository(db_session)

        result = await svc.get_events_per_hour(hours=24)
        assert isinstance(result, list)
        # At least one bucket should have events
        if result:
            total = sum(r["count"] for r in result)
            assert total == 3

    async def test_get_events_per_day(self, db_session) -> None:
        """get_events_per_day returns daily counts."""
        await self._seed_events(db_session, count=5)
        svc = MetricsRepository(db_session)

        result = await svc.get_events_per_day(days=30)
        assert isinstance(result, list)

    async def test_get_latency_distribution_empty(self, db_session) -> None:
        """get_latency_distribution returns zeros when no data."""
        svc = MetricsRepository(db_session)
        result = await svc.get_latency_distribution()

        assert result["p50"] == 0.0
        assert result["count"] == 0

    async def test_get_latency_distribution_with_data(self, db_session) -> None:
        """get_latency_distribution computes percentiles."""
        # Seed some source metrics
        for i, name in enumerate(["S1", "S2", "S3", "S4", "S5"]):
            m = SourceMetric(
                source=name,
                average_latency_ms=float((i + 1) * 100),
            )
            db_session.add(m)
        await db_session.flush()

        svc = MetricsRepository(db_session)
        result = await svc.get_latency_distribution()

        assert result["count"] == 5
        assert result["min"] == 100.0
        assert result["max"] == 500.0

    async def test_get_ingestion_success_rate_empty(self, db_session) -> None:
        """get_ingestion_success_rate returns 100% with no runs."""
        svc = MetricsRepository(db_session)
        result = await svc.get_ingestion_success_rate()

        assert result["total_runs"] == 0
        assert result["success_rate"] == 100.0

    async def test_get_ingestion_success_rate_with_data(self, db_session) -> None:
        """get_ingestion_success_rate calculates correctly."""
        run_repo = MetricsRepository(db_session)
        r1 = await run_repo.start_run(1)
        r2 = await run_repo.start_run(1)
        r3 = await run_repo.start_run(1)
        await run_repo.finish_run(r1.id, status="completed")
        await run_repo.finish_run(r2.id, status="completed")
        await run_repo.finish_run(r3.id, status="failed")

        svc = MetricsRepository(db_session)
        result = await svc.get_ingestion_success_rate()

        assert result["total_runs"] == 3
        assert result["successful"] == 2
        assert result["failed"] == 1
        assert 60.0 <= result["success_rate"] <= 70.0

    async def test_get_system_stats(self, db_session) -> None:
        """get_system_stats returns aggregate data."""
        await self._seed_events(db_session, count=3)
        svc = MetricsRepository(db_session)

        stats = await svc.get_system_stats()
        assert stats["total_events"] == 3
        assert "system" in stats
        assert "memory_used_mb" in stats["system"]

    async def test_get_sources_online_empty(self, db_session) -> None:
        """get_sources_online returns empty list when no recent success."""
        svc = MetricsRepository(db_session)
        result = await svc.get_sources_online()
        assert result == []

    async def test_get_sources_failing_empty(self, db_session) -> None:
        """get_sources_failing returns empty list when no failures."""
        svc = MetricsRepository(db_session)
        result = await svc.get_sources_failing()
        assert result == []
