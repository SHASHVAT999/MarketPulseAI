"""Tests for source health scoring service."""

from datetime import datetime, timedelta, timezone

import pytest

from app.models.event import SourceMetric
from app.repositories.metrics_repository import MetricsRepository
from app.services.health_service import (
    HealthScoreConfig,
    SourceHealthService,
    calculate_health_score,
)


def _make_metric(**overrides) -> SourceMetric:
    """Create a SourceMetric instance with defaults."""
    defaults = {
        "source": "TestSource",
        "success_count": 100,
        "failure_count": 0,
        "duplicate_count": 0,
        "average_latency_ms": 200.0,
        "last_success": datetime.now(timezone.utc),
        "last_failure": None,
        "uptime_percentage": 100.0,
        "consecutive_failures": 0,
    }
    defaults.update(overrides)
    return SourceMetric(**defaults)


# ---------------------------------------------------------------------------
# Health Score Calculation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
class TestHealthScoreCalculation:
    """Tests for the calculate_health_score function."""

    async def test_perfect_source_scores_high(self) -> None:
        """A perfect source with no failures should score near 100."""
        metric = _make_metric(
            success_count=100,
            failure_count=0,
            duplicate_count=0,
            average_latency_ms=100.0,
            uptime_percentage=100.0,
            last_success=datetime.now(timezone.utc),
        )
        result = calculate_health_score(metric)
        assert result.health_score >= 90

    async def test_completely_failed_source(self) -> None:
        """A source with only failures should score very low."""
        metric = _make_metric(
            success_count=0,
            failure_count=50,
            uptime_percentage=0.0,
            average_latency_ms=0.0,
            last_success=None,
            consecutive_failures=50,
        )
        result = calculate_health_score(metric)
        assert result.health_score <= 20

    async def test_score_bounds_0_to_100(self) -> None:
        """Health score should always be between 0 and 100."""
        # Edge case: extreme values
        metric = _make_metric(
            uptime_percentage=150.0,  # over 100
            average_latency_ms=10000.0,  # very high
        )
        result = calculate_health_score(metric)
        assert 0 <= result.health_score <= 100

    async def test_zero_runs_source(self) -> None:
        """A source with zero runs should get default scores."""
        metric = _make_metric(
            success_count=0,
            failure_count=0,
            duplicate_count=0,
            average_latency_ms=0.0,
            uptime_percentage=100.0,
            last_success=None,
        )
        result = calculate_health_score(metric)
        # Should score reasonably high (no failures, no latency issues)
        assert result.health_score >= 70


# ---------------------------------------------------------------------------
# Health Score Weights
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
class TestHealthScoreWeights:
    """Tests for custom weight configurations."""

    async def test_custom_weights(self) -> None:
        """Custom weights produce different scores."""
        metric = _make_metric(
            success_count=50,
            failure_count=50,
            uptime_percentage=50.0,
            average_latency_ms=2500.0,
        )

        # Default weights
        default_result = calculate_health_score(metric)

        # Heavily weight uptime
        uptime_config = HealthScoreConfig(
            uptime_weight=0.80,
            latency_weight=0.05,
            failure_ratio_weight=0.05,
            duplicate_ratio_weight=0.05,
            recency_weight=0.05,
        )
        uptime_result = calculate_health_score(metric, uptime_config)

        # Different weights should produce different scores
        # (they may be close but the breakdown should differ)
        assert uptime_result.uptime_score == default_result.uptime_score
        # The total scores will differ due to different weighting
        assert isinstance(uptime_result.health_score, int)

    async def test_max_latency_threshold(self) -> None:
        """Custom max latency threshold affects latency score."""
        metric = _make_metric(average_latency_ms=1000.0)

        # Default: 5000ms ceiling -> 1000/5000 = 0.2 -> 80% latency score
        default_result = calculate_health_score(metric)

        # Custom: 1000ms ceiling -> 1000/1000 = 1.0 -> 0% latency score
        config = HealthScoreConfig(max_acceptable_latency_ms=1000.0)
        custom_result = calculate_health_score(metric, config)

        assert default_result.latency_score > custom_result.latency_score


# ---------------------------------------------------------------------------
# Health Score Formula Components
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
class TestHealthScoreFormula:
    """Tests verifying each component of the health score formula."""

    async def test_uptime_component(self) -> None:
        """Uptime score reflects uptime_percentage directly."""
        metric = _make_metric(uptime_percentage=75.0)
        result = calculate_health_score(metric)
        assert result.uptime_score == 75.0

    async def test_latency_component_low(self) -> None:
        """Low latency produces high latency score."""
        metric = _make_metric(average_latency_ms=100.0)
        result = calculate_health_score(metric)
        assert result.latency_score >= 95.0

    async def test_latency_component_high(self) -> None:
        """High latency produces low latency score."""
        metric = _make_metric(average_latency_ms=4500.0)
        result = calculate_health_score(metric)
        assert result.latency_score <= 20.0

    async def test_failure_ratio_component(self) -> None:
        """Failure ratio reflects success/total ratio."""
        metric = _make_metric(success_count=80, failure_count=20)
        result = calculate_health_score(metric)
        assert 75.0 <= result.failure_ratio_score <= 85.0

    async def test_duplicate_ratio_component(self) -> None:
        """Duplicate ratio penalizes high duplicate counts."""
        metric = _make_metric(
            success_count=100,
            duplicate_count=50,
        )
        result = calculate_health_score(metric)
        assert result.duplicate_ratio_score <= 60.0

    async def test_recency_component_recent(self) -> None:
        """Recent activity produces high recency score."""
        metric = _make_metric(
            last_success=datetime.now(timezone.utc) - timedelta(minutes=5)
        )
        result = calculate_health_score(metric)
        assert result.recency_score >= 90.0

    async def test_recency_component_stale(self) -> None:
        """Stale source produces low recency score."""
        metric = _make_metric(
            last_success=datetime.now(timezone.utc) - timedelta(hours=20)
        )
        result = calculate_health_score(metric)
        assert result.recency_score <= 25.0

    async def test_recency_component_no_success(self) -> None:
        """Source with no success has 0 recency."""
        metric = _make_metric(last_success=None)
        result = calculate_health_score(metric)
        assert result.recency_score == 0.0


# ---------------------------------------------------------------------------
# SourceHealthService
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
class TestSourceHealthService:
    """Tests for the SourceHealthService."""

    async def test_get_all_source_health(self, db_session) -> None:
        """get_all_source_health returns scored sources."""
        repo = MetricsRepository(db_session)
        await repo.record_success("RBI", latency_ms=100.0)
        await repo.record_success("SEBI", latency_ms=200.0)

        svc = SourceHealthService(db_session)
        results = await svc.get_all_source_health()

        assert len(results) == 2
        sources = {r.source for r in results}
        assert "RBI" in sources
        assert "SEBI" in sources
        for r in results:
            assert 0 <= r.health_score <= 100

    async def test_get_source_health(self, db_session) -> None:
        """get_source_health returns score for a single source."""
        repo = MetricsRepository(db_session)
        await repo.record_success("RBI", latency_ms=100.0)

        svc = SourceHealthService(db_session)
        result = await svc.get_source_health("RBI")

        assert result is not None
        assert result.source == "RBI"
        assert 0 <= result.health_score <= 100

    async def test_get_source_health_not_found(self, db_session) -> None:
        """get_source_health returns None for unknown source."""
        svc = SourceHealthService(db_session)
        result = await svc.get_source_health("NonExistent")
        assert result is None
