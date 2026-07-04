"""Tests for admin API endpoints."""

from datetime import datetime, timezone

import pytest

from app.models.event import Event, IngestionRun


@pytest.mark.asyncio
class TestAdminMetrics:
    """Tests for GET /admin/metrics."""

    async def test_metrics_returns_200(self, client) -> None:
        """Metrics endpoint returns 200 with valid structure."""
        response = await client.get("/admin/metrics")
        assert response.status_code == 200
        data = response.json()
        assert "events_per_hour" in data
        assert "events_per_day" in data
        assert "ingestion_success_rate" in data
        assert "latency_distribution" in data
        assert "duplicates_per_day" in data


@pytest.mark.asyncio
class TestAdminHealth:
    """Tests for GET /admin/health."""

    async def test_health_returns_200(self, client) -> None:
        """Health endpoint returns 200 with status."""
        response = await client.get("/admin/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("ok", "degraded")
        assert "database" in data
        assert "database_type" in data
        assert "system" in data

    async def test_health_includes_system_info(self, client) -> None:
        """Health endpoint includes memory and CPU info."""
        response = await client.get("/admin/health")
        data = response.json()
        system = data["system"]
        assert "memory_used_mb" in system
        assert "memory_total_mb" in system
        assert "cpu_percent" in system


@pytest.mark.asyncio
class TestAdminSources:
    """Tests for GET /admin/sources."""

    async def test_sources_returns_list(self, client) -> None:
        """Sources endpoint returns a list of all sources."""
        response = await client.get("/admin/sources")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    async def test_source_has_health_score(self, client) -> None:
        """Each source includes a health_score field."""
        response = await client.get("/admin/sources")
        data = response.json()
        for source in data:
            assert "health_score" in source
            assert 0 <= source["health_score"] <= 100

    async def test_source_has_metrics_fields(self, client) -> None:
        """Each source includes metrics fields."""
        response = await client.get("/admin/sources")
        source = response.json()[0]
        assert "success_count" in source
        assert "failure_count" in source
        assert "uptime_percentage" in source


@pytest.mark.asyncio
class TestAdminSourceDetail:
    """Tests for GET /admin/source/{name}."""

    async def test_source_detail_found(self, client) -> None:
        """Known source returns 200 with details."""
        response = await client.get("/admin/source/RBI")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "RBI"
        assert "health_score" in data

    async def test_source_detail_not_found(self, client) -> None:
        """Unknown source returns 404."""
        response = await client.get("/admin/source/NonExistent")
        assert response.status_code == 404


@pytest.mark.asyncio
class TestAdminSourceUpdate:
    """Tests for PATCH /admin/source/{name}."""

    async def test_update_source_enabled(self, client) -> None:
        """PATCH can disable a source."""
        response = await client.patch(
            "/admin/source/PIB",
            json={"enabled": False},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["enabled"] is False

        # Re-enable for other tests
        await client.patch(
            "/admin/source/PIB",
            json={"enabled": True},
        )

    async def test_update_source_poll_interval(self, client) -> None:
        """PATCH can change poll interval."""
        response = await client.patch(
            "/admin/source/PIB",
            json={"poll_interval": 600},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["poll_interval_seconds"] == 600

    async def test_update_source_not_found(self, client) -> None:
        """PATCH on unknown source returns 404."""
        response = await client.patch(
            "/admin/source/NonExistent",
            json={"enabled": False},
        )
        assert response.status_code == 404


@pytest.mark.asyncio
class TestAdminIngestionRuns:
    """Tests for GET /admin/ingestion-runs."""

    async def test_ingestion_runs_empty(self, client) -> None:
        """Empty runs returns empty list."""
        response = await client.get("/admin/ingestion-runs")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    async def test_ingestion_runs_with_data(self, client, db_session) -> None:
        """Returns seeded ingestion runs."""
        run = IngestionRun(
            sources_polled=3,
            status="completed",
            events_found=10,
            events_inserted=8,
            duplicates=2,
        )
        db_session.add(run)
        await db_session.commit()

        response = await client.get("/admin/ingestion-runs")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1


@pytest.mark.asyncio
class TestAdminReplay:
    """Tests for POST /admin/replay."""

    async def test_replay_no_target(self, client) -> None:
        """Replay with no target returns failure."""
        response = await client.post("/admin/replay", json={})
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False

    async def test_replay_event_not_found(self, client) -> None:
        """Replay non-existent event."""
        response = await client.post("/admin/replay", json={"event_id": 99999})
        assert response.status_code == 200
        data = response.json()
        # The event won't be found but the endpoint should handle it
        assert "success" in data


@pytest.mark.asyncio
class TestAdminStats:
    """Tests for GET /admin/stats."""

    async def test_stats_returns_200(self, client) -> None:
        """Stats endpoint returns 200 with aggregate data."""
        response = await client.get("/admin/stats")
        assert response.status_code == 200
        data = response.json()
        assert "total_events" in data
        assert "total_sources_tracked" in data
        assert "events_last_24h" in data
        assert "system" in data

    async def test_stats_with_events(self, client, db_session) -> None:
        """Stats reflect seeded events."""
        for i in range(5):
            event = Event(
                title=f"Stats Event {i}",
                source="RBI",
                event_hash=f"{'s' * 60}{i:04d}",
                fetched_at=datetime.now(timezone.utc),
                event_type="rss",
            )
            db_session.add(event)
        await db_session.commit()

        response = await client.get("/admin/stats")
        data = response.json()
        assert data["total_events"] == 5
