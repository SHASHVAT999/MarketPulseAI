"""Tests for FastAPI endpoints."""

from datetime import datetime, timezone

import pytest

from app.models.event import Event


@pytest.mark.asyncio
class TestHealthEndpoint:
    """Tests for GET /health."""

    async def test_health_returns_ok(self, client) -> None:
        """Health endpoint returns status ok."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "timestamp" in data


@pytest.mark.asyncio
class TestSourcesEndpoint:
    """Tests for GET /sources."""

    async def test_sources_returns_list(self, client) -> None:
        """Sources endpoint returns a list of configured sources."""
        response = await client.get("/sources")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    async def test_source_has_required_fields(self, client) -> None:
        """Each source has all required fields."""
        response = await client.get("/sources")
        source = response.json()[0]
        assert "name" in source
        assert "url" in source
        assert "country" in source
        assert "category" in source
        assert "poll_interval_seconds" in source
        assert "enabled" in source


@pytest.mark.asyncio
class TestEventsEndpoints:
    """Tests for /events endpoints."""

    async def _seed_events(self, db_session, count: int = 3) -> None:
        """Insert test events into the database."""
        for i in range(count):
            event = Event(
                title=f"Test Event {i}",
                summary=f"Summary {i}",
                source="RBI" if i % 2 == 0 else "SEBI",
                country="India" if i % 2 == 0 else "United States",
                category="Central Bank",
                event_hash=f"{'0' * 60}{i:04d}",
                fetched_at=datetime.now(timezone.utc),
                published_at=datetime(2024, 1, 15 + i, tzinfo=timezone.utc),
                event_type="rss",
            )
            db_session.add(event)
        await db_session.commit()

    async def test_list_events_empty(self, client) -> None:
        """Empty database returns empty items list."""
        response = await client.get("/events")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []

    async def test_list_events_with_data(self, client, db_session) -> None:
        """Events endpoint returns seeded data."""
        await self._seed_events(db_session, count=3)
        response = await client.get("/events")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 3
        assert len(data["items"]) == 3

    async def test_list_events_pagination(self, client, db_session) -> None:
        """Pagination with limit and offset works."""
        await self._seed_events(db_session, count=5)
        response = await client.get("/events?limit=2&offset=0")
        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 5

        response2 = await client.get("/events?limit=2&offset=2")
        data2 = response2.json()
        assert len(data2["items"]) == 2

    async def test_list_events_filter_by_country(self, client, db_session) -> None:
        """Country filter returns only matching events."""
        await self._seed_events(db_session, count=4)
        response = await client.get("/events?country=India")
        data = response.json()
        for item in data["items"]:
            assert item["country"] == "India"

    async def test_list_events_filter_by_source(self, client, db_session) -> None:
        """Source filter returns only matching events."""
        await self._seed_events(db_session, count=4)
        response = await client.get("/events?source=RBI")
        data = response.json()
        for item in data["items"]:
            assert item["source"] == "RBI"

    async def test_get_event_by_id(self, client, db_session) -> None:
        """Retrieve a single event by ID."""
        await self._seed_events(db_session, count=1)
        response = await client.get("/events/1")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 1
        assert data["title"] == "Test Event 0"

    async def test_get_event_not_found(self, client) -> None:
        """Non-existent event ID returns 404."""
        response = await client.get("/events/99999")
        assert response.status_code == 404

    async def test_latest_events(self, client, db_session) -> None:
        """Latest events endpoint returns results sorted by published_at desc."""
        await self._seed_events(db_session, count=5)
        response = await client.get("/events/latest?limit=3")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 3
        # Verify descending order
        dates = [item["published_at"] for item in data["items"]]
        assert dates == sorted(dates, reverse=True)

    async def test_list_events_sort_asc(self, client, db_session) -> None:
        """Sort ascending by published_at."""
        await self._seed_events(db_session, count=3)
        response = await client.get("/events?sort_by=published_at&sort_order=asc")
        data = response.json()
        dates = [item["published_at"] for item in data["items"]]
        assert dates == sorted(dates)
