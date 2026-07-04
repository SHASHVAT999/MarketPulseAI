"""Source health scoring service.

Calculates a 0–100 health score for each RSS source based on
configurable weighted metrics: uptime, latency, failure ratio,
duplicate ratio, and recency of activity.
"""

from datetime import datetime, timezone

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import SourceMetric
from app.repositories.metrics_repository import MetricsRepository


class HealthScoreConfig(BaseModel):
    """Configurable weights for the health score formula.

    All weights should sum to 1.0.
    """

    uptime_weight: float = 0.40
    latency_weight: float = 0.20
    failure_ratio_weight: float = 0.20
    duplicate_ratio_weight: float = 0.10
    recency_weight: float = 0.10

    # Thresholds
    max_acceptable_latency_ms: float = 5000.0
    recency_decay_hours: float = 24.0


class SourceHealthResult(BaseModel):
    """Health score result for a single source."""

    source: str
    health_score: int
    uptime_score: float
    latency_score: float
    failure_ratio_score: float
    duplicate_ratio_score: float
    recency_score: float
    success_count: int
    failure_count: int
    duplicate_count: int
    average_latency_ms: float
    uptime_percentage: float
    consecutive_failures: int
    last_success: datetime | None
    last_failure: datetime | None


def calculate_health_score(
    metric: SourceMetric,
    config: HealthScoreConfig | None = None,
) -> SourceHealthResult:
    """Calculate a health score (0–100) for a source based on its metrics.

    Formula components:
    - Uptime: Direct uptime_percentage (0–100)
    - Latency: Inverse normalized against max_acceptable_latency_ms
    - Failure ratio: 1 - (failures / total), scaled to 100
    - Duplicate ratio: 1 - (duplicates / total_events), scaled to 100
    - Recency: Exponential decay over recency_decay_hours since last success

    Args:
        metric: The source's metric record.
        config: Optional custom weight configuration.

    Returns:
        A SourceHealthResult with the computed score and breakdowns.
    """
    cfg = config or HealthScoreConfig()

    # --- Uptime score (0–100) ---
    uptime_score = min(metric.uptime_percentage, 100.0)

    # --- Latency score (0–100) ---
    if metric.success_count == 0:
        if metric.failure_count == 0:
            latency_score = 100.0
            duplicate_ratio_score = 100.0
        else:
            latency_score = 0.0
            duplicate_ratio_score = 0.0
    else:
        if metric.average_latency_ms <= 0:
            latency_score = 100.0
        else:
            ratio = metric.average_latency_ms / cfg.max_acceptable_latency_ms
            latency_score = max(0.0, (1.0 - ratio) * 100.0)

        total_events = metric.success_count
        dup_ratio = metric.duplicate_count / max(total_events, 1)
        duplicate_ratio_score = max(0.0, (1.0 - dup_ratio) * 100.0)

    # --- Failure ratio score (0–100) ---
    total_runs = metric.success_count + metric.failure_count
    if total_runs == 0:
        failure_ratio_score = 100.0
    else:
        failure_ratio_score = (metric.success_count / total_runs) * 100.0

    # --- Recency score (0–100) ---
    if metric.last_success is None:
        recency_score = 0.0
    else:
        now = datetime.now(timezone.utc)
        last = metric.last_success
        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        hours_since = (now - last).total_seconds() / 3600.0
        decay = max(0.0, 1.0 - (hours_since / cfg.recency_decay_hours))
        recency_score = decay * 100.0

    # --- Weighted total ---
    raw_score = (
        uptime_score * cfg.uptime_weight
        + latency_score * cfg.latency_weight
        + failure_ratio_score * cfg.failure_ratio_weight
        + duplicate_ratio_score * cfg.duplicate_ratio_weight
        + recency_score * cfg.recency_weight
    )

    health_score = max(0, min(100, round(raw_score)))

    return SourceHealthResult(
        source=metric.source,
        health_score=health_score,
        uptime_score=round(uptime_score, 2),
        latency_score=round(latency_score, 2),
        failure_ratio_score=round(failure_ratio_score, 2),
        duplicate_ratio_score=round(duplicate_ratio_score, 2),
        recency_score=round(recency_score, 2),
        success_count=metric.success_count,
        failure_count=metric.failure_count,
        duplicate_count=metric.duplicate_count,
        average_latency_ms=metric.average_latency_ms,
        uptime_percentage=metric.uptime_percentage,
        consecutive_failures=metric.consecutive_failures,
        last_success=metric.last_success,
        last_failure=metric.last_failure,
    )


class SourceHealthService:
    """Service layer for computing source health scores."""

    def __init__(
        self,
        session: AsyncSession,
        config: HealthScoreConfig | None = None,
    ) -> None:
        self._session = session
        self._config = config or HealthScoreConfig()
        self._repo = MetricsRepository(session)

    async def get_all_source_health(self) -> list[SourceHealthResult]:
        """Calculate health scores for all tracked sources.

        Returns:
            List of SourceHealthResult instances.
        """
        metrics = await self._repo.get_all()
        return [calculate_health_score(m, self._config) for m in metrics]

    async def get_source_health(self, source_name: str) -> SourceHealthResult | None:
        """Calculate health score for a single source.

        Args:
            source_name: The source to score.

        Returns:
            SourceHealthResult, or None if source has no metrics.
        """
        metric = await self._repo.get_by_source(source_name)
        if metric is None:
            return None
        return calculate_health_score(metric, self._config)
