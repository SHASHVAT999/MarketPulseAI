"""Observability and metrics aggregation service.

Provides system-wide metrics queries: events per hour/day, source
status, duplicate rates, latency distribution, ingestion success
rate, and scheduler uptime.
"""

from datetime import datetime, timedelta, timezone

import psutil
import structlog
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event, EventProcessingLog, IngestionRun, SourceMetric

logger = structlog.get_logger(__name__)


class MetricsRepository:
    """Aggregates system-wide observability metrics from the database."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Event throughput
    # ------------------------------------------------------------------

    async def get_events_per_hour(self, hours: int = 24) -> list[dict]:
        """Count events created per hour for the last N hours.

        Args:
            hours: Number of hours to look back.

        Returns:
            List of dicts with 'hour' and 'count' keys.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        stmt = (
            select(
                func.strftime("%Y-%m-%dT%H:00:00", Event.created_at).label("hour"),
                func.count(Event.id).label("count"),
            )
            .where(Event.created_at >= cutoff)
            .group_by("hour")
            .order_by("hour")
        )

        result = await self._session.execute(stmt)
        return [{"hour": row.hour, "count": row.count} for row in result.fetchall()]

    async def get_events_per_day(self, days: int = 30) -> list[dict]:
        """Count events created per day for the last N days.

        Args:
            days: Number of days to look back.

        Returns:
            List of dicts with 'date' and 'count' keys.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        stmt = (
            select(
                func.strftime("%Y-%m-%d", Event.created_at).label("date"),
                func.count(Event.id).label("count"),
            )
            .where(Event.created_at >= cutoff)
            .group_by("date")
            .order_by("date")
        )

        result = await self._session.execute(stmt)
        return [{"date": row.date, "count": row.count} for row in result.fetchall()]

    # ------------------------------------------------------------------
    # Source status
    # ------------------------------------------------------------------

    async def get_sources_online(self) -> list[dict]:
        """Return sources with recent successful ingestion (last 1 hour).

        Returns:
            List of dicts with source name and last success time.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(hours=1)
        stmt = (
            select(SourceMetric.source, SourceMetric.last_success)
            .where(SourceMetric.last_success >= cutoff)
            .order_by(SourceMetric.source)
        )
        result = await self._session.execute(stmt)
        return [
            {
                "source": row.source,
                "last_success": (
                    row.last_success.isoformat() if row.last_success else None
                ),
            }
            for row in result.fetchall()
        ]

    async def get_sources_failing(self, consecutive_threshold: int = 3) -> list[dict]:
        """Return sources with consecutive failures above threshold.

        Args:
            consecutive_threshold: Minimum consecutive failures to report.

        Returns:
            List of dicts with source name and failure details.
        """
        stmt = (
            select(
                SourceMetric.source,
                SourceMetric.consecutive_failures,
                SourceMetric.last_failure,
            )
            .where(SourceMetric.consecutive_failures >= consecutive_threshold)
            .order_by(SourceMetric.consecutive_failures.desc())
        )
        result = await self._session.execute(stmt)
        return [
            {
                "source": row.source,
                "consecutive_failures": row.consecutive_failures,
                "last_failure": (
                    row.last_failure.isoformat() if row.last_failure else None
                ),
            }
            for row in result.fetchall()
        ]

    # ------------------------------------------------------------------
    # Duplicates
    # ------------------------------------------------------------------

    async def get_duplicates_per_day(self, days: int = 7) -> list[dict]:
        """Get daily duplicate counts from ingestion runs.

        Args:
            days: Number of days to look back.

        Returns:
            List of dicts with 'date' and 'duplicates' keys.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        stmt = (
            select(
                func.strftime("%Y-%m-%d", IngestionRun.started_at).label("date"),
                func.sum(IngestionRun.duplicates).label("duplicates"),
            )
            .where(IngestionRun.started_at >= cutoff)
            .group_by("date")
            .order_by("date")
        )
        result = await self._session.execute(stmt)
        return [
            {"date": row.date, "duplicates": row.duplicates or 0}
            for row in result.fetchall()
        ]

    # ------------------------------------------------------------------
    # Latency
    # ------------------------------------------------------------------

    async def get_latency_distribution(self) -> dict:
        """Calculate latency percentiles from source metrics.

        Returns:
            Dict with p50, p90, p99, min, max, and avg latency values.
        """
        stmt = select(SourceMetric.average_latency_ms).order_by(
            SourceMetric.average_latency_ms
        )
        result = await self._session.execute(stmt)
        latencies = [row[0] for row in result.fetchall()]

        if not latencies:
            return {
                "p50": 0.0,
                "p90": 0.0,
                "p99": 0.0,
                "min": 0.0,
                "max": 0.0,
                "avg": 0.0,
                "count": 0,
            }

        n = len(latencies)
        return {
            "p50": round(latencies[int(n * 0.50)], 2),
            "p90": round(latencies[min(int(n * 0.90), n - 1)], 2),
            "p99": round(latencies[min(int(n * 0.99), n - 1)], 2),
            "min": round(latencies[0], 2),
            "max": round(latencies[-1], 2),
            "avg": round(sum(latencies) / n, 2),
            "count": n,
        }

    # ------------------------------------------------------------------
    # Ingestion success rate
    # ------------------------------------------------------------------

    async def get_ingestion_success_rate(self, days: int = 7) -> dict:
        """Calculate the ingestion success rate over the last N days.

        Returns:
            Dict with total_runs, successful, failed, and success_rate.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        stmt = select(
            func.count(IngestionRun.id).label("total"),
            func.sum(
                case(
                    (IngestionRun.status == "completed", 1),
                    else_=0,
                )
            ).label("successful"),
            func.sum(
                case(
                    (IngestionRun.status == "failed", 1),
                    else_=0,
                )
            ).label("failed"),
        ).where(IngestionRun.started_at >= cutoff)

        result = await self._session.execute(stmt)
        row = result.one()
        total = row.total or 0
        successful = row.successful or 0
        failed = row.failed or 0

        return {
            "total_runs": total,
            "successful": successful,
            "failed": failed,
            "success_rate": round(
                (successful / total * 100.0) if total > 0 else 100.0, 2
            ),
        }

    # ------------------------------------------------------------------
    # Scheduler status
    # ------------------------------------------------------------------

    async def get_scheduler_uptime(self) -> dict:
        """Return scheduler status and uptime information.

        Returns:
            Dict with scheduler running status and job count.
        """
        from app.rss.scheduler import _scheduler

        if _scheduler is not None and _scheduler.running:
            jobs = _scheduler.get_jobs()
            return {
                "running": True,
                "job_count": len(jobs),
                "jobs": [
                    {"id": j.id, "name": j.name, "next_run": str(j.next_run_time)}
                    for j in jobs
                ],
            }
        return {"running": False, "job_count": 0, "jobs": []}

    # ------------------------------------------------------------------
    # System stats
    # ------------------------------------------------------------------

    async def get_system_stats(self) -> dict:
        """Aggregate dashboard-level statistics.

        Returns:
            Dict with total events, sources, recent activity, and system info.
        """
        # Total events
        total_events_stmt = select(func.count(Event.id))
        total_events = (await self._session.execute(total_events_stmt)).scalar_one()

        # Total sources tracked
        total_sources_stmt = select(func.count(SourceMetric.id))
        total_sources = (await self._session.execute(total_sources_stmt)).scalar_one()

        # Events last 24h
        cutoff_24h = datetime.now(timezone.utc) - timedelta(hours=24)
        events_24h_stmt = select(func.count(Event.id)).where(
            Event.created_at >= cutoff_24h
        )
        events_24h = (await self._session.execute(events_24h_stmt)).scalar_one()

        # Latest ingestion run
        latest_run_stmt = (
            select(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(1)
        )
        latest_run_result = await self._session.execute(latest_run_stmt)
        latest_run = latest_run_result.scalar_one_or_none()

        # System resources
        memory = psutil.virtual_memory()

        return {
            "total_events": total_events,
            "total_sources_tracked": total_sources,
            "events_last_24h": events_24h,
            "latest_run": (
                {
                    "id": latest_run.id,
                    "status": latest_run.status,
                    "started_at": latest_run.started_at.isoformat(),
                    "events_inserted": latest_run.events_inserted,
                }
                if latest_run
                else None
            ),
            "system": {
                "memory_used_mb": round(memory.used / 1024 / 1024, 1),
                "memory_total_mb": round(memory.total / 1024 / 1024, 1),
                "memory_percent": memory.percent,
                "cpu_percent": psutil.cpu_percent(interval=0),
            },
        }

    # --- Migrated Repository Methods ---

    async def get_or_create(self, source_name: str) -> SourceMetric:
        """Get an existing source metric record or create a new one.

        Args:
            source_name: The source name to look up or create.

        Returns:
            The existing or newly created SourceMetric.
        """
        metric = await self.get_by_source(source_name)
        if metric is not None:
            return metric

        metric = SourceMetric(source=source_name)
        self._session.add(metric)
        await self._session.flush()
        return metric

    async def record_success(
        self,
        source_name: str,
        latency_ms: float,
        duplicates: int = 0,
        events_inserted: int = 0,
    ) -> SourceMetric:
        """Record a successful ingestion for a source.

        Updates counters, latency average, uptime, and resets
        consecutive failures.

        Args:
            source_name: The source that succeeded.
            latency_ms: Time taken for this fetch in milliseconds.
            duplicates: Number of duplicate events found.
            events_inserted: Number of new events inserted.
        """
        metric = await self.get_or_create(source_name)

        metric.success_count += 1
        metric.duplicate_count += duplicates
        metric.consecutive_failures = 0
        metric.last_success = datetime.now(timezone.utc)

        # Running average latency
        total_runs = metric.success_count + metric.failure_count
        if total_runs > 0:
            metric.average_latency_ms = (
                metric.average_latency_ms * (total_runs - 1) + latency_ms
            ) / total_runs
        else:
            metric.average_latency_ms = latency_ms

        # Uptime percentage
        total = metric.success_count + metric.failure_count
        metric.uptime_percentage = (
            (metric.success_count / total * 100.0) if total > 0 else 100.0
        )

        await self._session.flush()
        return metric

    async def record_failure(
        self,
        source_name: str,
        error_message: str | None = None,
    ) -> SourceMetric:
        """Record a failed ingestion for a source.

        Increments failure counters and consecutive failure streak.

        Args:
            source_name: The source that failed.
            error_message: Optional error details (not stored in metric,
                          but can be used for logging).
        """
        metric = await self.get_or_create(source_name)

        metric.failure_count += 1
        metric.consecutive_failures += 1
        metric.last_failure = datetime.now(timezone.utc)

        # Update uptime percentage
        total = metric.success_count + metric.failure_count
        metric.uptime_percentage = (
            (metric.success_count / total * 100.0) if total > 0 else 0.0
        )

        await self._session.flush()
        return metric

    async def get_all(self) -> list[SourceMetric]:
        """Return all source metric records.

        Returns:
            List of all SourceMetric instances.
        """
        stmt = select(SourceMetric).order_by(SourceMetric.source)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_source(self, source_name: str) -> SourceMetric | None:
        """Fetch metrics for a specific source.

        Args:
            source_name: The source name to look up.

        Returns:
            The SourceMetric or None.
        """
        stmt = select(SourceMetric).where(SourceMetric.source == source_name)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def reset(self, source_name: str) -> SourceMetric | None:
        """Reset all counters for a source.

        Args:
            source_name: The source name to reset.

        Returns:
            The reset SourceMetric, or None if not found.
        """
        metric = await self.get_by_source(source_name)
        if metric is None:
            return None

        metric.success_count = 0
        metric.failure_count = 0
        metric.duplicate_count = 0
        metric.average_latency_ms = 0.0
        metric.consecutive_failures = 0
        metric.uptime_percentage = 100.0
        metric.last_success = None
        metric.last_failure = None

        await self._session.flush()
        return metric

    async def start_run(self, sources_polled: int) -> IngestionRun:
        """Create a new ingestion run record with status 'running'.

        Args:
            sources_polled: Number of sources being polled in this run.

        Returns:
            The newly created IngestionRun.
        """
        run = IngestionRun(
            sources_polled=sources_polled,
            status="running",
        )
        self._session.add(run)
        await self._session.flush()
        return run

    async def finish_run(
        self,
        run_id: int,
        *,
        sources_failed: int = 0,
        events_found: int = 0,
        events_inserted: int = 0,
        duplicates: int = 0,
        errors: int = 0,
        status: str = "completed",
    ) -> IngestionRun | None:
        """Finalize an ingestion run with aggregated statistics.

        Args:
            run_id: The run to finalize.
            sources_failed: Number of sources that failed.
            events_found: Total events found across all sources.
            events_inserted: Total new events inserted.
            duplicates: Total duplicate events skipped.
            errors: Total errors encountered.
            status: Final status ('completed', 'failed', 'partial').

        Returns:
            The updated IngestionRun, or None if not found.
        """
        run = await self.get_by_id(run_id)
        if run is None:
            return None

        now = datetime.now(timezone.utc)
        run.finished_at = now
        started_at = run.started_at
        if started_at.tzinfo is None:
            started_at = started_at.replace(tzinfo=timezone.utc)
        run.duration_ms = int((now - started_at).total_seconds() * 1000)
        run.sources_failed = sources_failed
        run.events_found = events_found
        run.events_inserted = events_inserted
        run.duplicates = duplicates
        run.errors = errors
        run.status = status

        await self._session.flush()
        return run

    async def get_by_id(self, run_id: int) -> IngestionRun | None:
        """Fetch a single run by ID.

        Args:
            run_id: The run primary key.

        Returns:
            The IngestionRun or None.
        """
        return await self._session.get(IngestionRun, run_id)

    async def get_recent(self, limit: int = 20) -> list[IngestionRun]:
        """Return the most recent ingestion runs.

        Args:
            limit: Maximum number of runs to return.

        Returns:
            List of IngestionRun instances.
        """
        stmt = (
            select(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_failed(self, limit: int = 50) -> list[IngestionRun]:
        """Return recent failed ingestion runs.

        Args:
            limit: Maximum number of runs to return.

        Returns:
            List of failed IngestionRun instances.
        """
        stmt = (
            select(IngestionRun)
            .where(IngestionRun.status == "failed")
            .order_by(IngestionRun.started_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def count(self) -> int:
        """Return total number of ingestion runs."""
        stmt = select(func.count(IngestionRun.id))
        result = await self._session.execute(stmt)
        return result.scalar_one()

    async def log(
        self,
        event_id: int,
        stage: str,
        status: str,
        message: str | None = None,
    ) -> EventProcessingLog:
        """Create a processing log entry for an event.

        Args:
            event_id: The event being processed.
            stage: Processing stage (e.g. 'fetch', 'normalize', 'persist').
            status: Stage outcome ('success', 'failure', 'skipped').
            message: Optional detail message.

        Returns:
            The created EventProcessingLog.
        """
        log_entry = EventProcessingLog(
            event_id=event_id,
            stage=stage,
            status=status,
            message=message,
        )
        self._session.add(log_entry)
        await self._session.flush()
        return log_entry

    async def get_logs_for_event(self, event_id: int) -> list[EventProcessingLog]:
        """Return all processing logs for a specific event.

        Args:
            event_id: The event to look up logs for.

        Returns:
            List of EventProcessingLog entries.
        """
        stmt = (
            select(EventProcessingLog)
            .where(EventProcessingLog.event_id == event_id)
            .order_by(EventProcessingLog.timestamp.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
