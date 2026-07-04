"""Tests for the EventRepository."""

from datetime import datetime, timezone

import pytest

from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreate, EventFilters


def _make_event(
    title: str = "Test Event",
    source: str = "RBI",
    country: str = "India",
    event_hash: str | None = None,
    published_at: datetime | None = None,
) -> EventCreate:
    """Helper to create an EventCreate instance."""
    from app.rss.rss_fetcher import generate_hash

    pub = published_at or datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    return EventCreate(
        title=title,
        summary="A summary",
        content="Full content",
        link="https://example.com/1",
        source=source,
        country=country,
        category="Central Bank",
        published_at=pub,
        event_type="rss",
        raw_payload='{"test": true}',
        event_hash=event_hash or generate_hash(title, pub, source),
    )


@pytest.mark.asyncio
class TestEventRepository:
    """Test suite for EventRepository CRUD operations."""

    async def test_create_event(self, db_session) -> None:
        """Successfully create a new event."""
        repo = EventRepository(db_session)
        event_data = _make_event()
        result = await repo.create(event_data)
        assert result is not None
        assert result.title == "Test Event"
        assert result.id is not None

    async def test_create_returns_none_for_duplicate(self, db_session) -> None:
        """Creating an event with the same hash returns None."""
        repo = EventRepository(db_session)
        event_data = _make_event(event_hash="abc123def456" * 4 + "abcdef1234567890")
        # Normalize to 64 chars
        event_data.event_hash = "a" * 64
        await repo.create(event_data)
        await db_session.flush()

        duplicate = _make_event(title="Different Title")
        duplicate.event_hash = "a" * 64
        result = await repo.create(duplicate)
        assert result is None

    async def test_exists_returns_true_for_existing(self, db_session) -> None:
        """exists() returns True when the hash is in the database."""
        repo = EventRepository(db_session)
        event_data = _make_event()
        await repo.create(event_data)
        await db_session.flush()
        assert await repo.exists(event_data.event_hash) is True

    async def test_exists_returns_false_for_missing(self, db_session) -> None:
        """exists() returns False for an unknown hash."""
        repo = EventRepository(db_session)
        assert await repo.exists("nonexistent" * 6 + "aa") is False

    async def test_get_by_id(self, db_session) -> None:
        """Retrieve an event by primary key."""
        repo = EventRepository(db_session)
        event_data = _make_event()
        created = await repo.create(event_data)
        await db_session.flush()
        assert created is not None

        fetched = await repo.get(created.id)
        assert fetched is not None
        assert fetched.title == "Test Event"

    async def test_get_returns_none_for_missing(self, db_session) -> None:
        """get() returns None when the ID doesn't exist."""
        repo = EventRepository(db_session)
        result = await repo.get(99999)
        assert result is None

    async def test_list_returns_events(self, db_session) -> None:
        """list() returns inserted events."""
        repo = EventRepository(db_session)
        for i in range(3):
            await repo.create(
                _make_event(
                    title=f"Event {i}",
                    event_hash=f"{'0' * 60}{i:04d}",
                )
            )
        await db_session.flush()

        results = await repo.list(limit=10, offset=0)
        assert len(results) == 3

    async def test_list_with_country_filter(self, db_session) -> None:
        """list() filters by country."""
        repo = EventRepository(db_session)
        await repo.create(
            _make_event(title="India Event", country="India", event_hash="i" * 64)
        )
        await repo.create(
            _make_event(title="US Event", country="United States", event_hash="u" * 64)
        )
        await db_session.flush()

        filters = EventFilters(country="India")
        results = await repo.list(filters=filters, limit=10, offset=0)
        assert len(results) == 1
        assert results[0].country == "India"

    async def test_list_with_source_filter(self, db_session) -> None:
        """list() filters by source."""
        repo = EventRepository(db_session)
        await repo.create(
            _make_event(title="RBI Event", source="RBI", event_hash="r" * 64)
        )
        await repo.create(
            _make_event(title="SEBI Event", source="SEBI", event_hash="s" * 64)
        )
        await db_session.flush()

        filters = EventFilters(source="SEBI")
        results = await repo.list(filters=filters, limit=10, offset=0)
        assert len(results) == 1
        assert results[0].source == "SEBI"

    async def test_list_pagination(self, db_session) -> None:
        """list() respects limit and offset."""
        repo = EventRepository(db_session)
        for i in range(5):
            await repo.create(
                _make_event(title=f"Event {i}", event_hash=f"{'0' * 60}{i:04d}")
            )
        await db_session.flush()

        page1 = await repo.list(limit=2, offset=0)
        page2 = await repo.list(limit=2, offset=2)
        assert len(page1) == 2
        assert len(page2) == 2
        assert page1[0].id != page2[0].id

    async def test_count(self, db_session) -> None:
        """count() returns the total number of events."""
        repo = EventRepository(db_session)
        for i in range(4):
            await repo.create(
                _make_event(title=f"Event {i}", event_hash=f"{'0' * 60}{i:04d}")
            )
        await db_session.flush()
        assert await repo.count() == 4

    async def test_count_with_filter(self, db_session) -> None:
        """count() respects filters."""
        repo = EventRepository(db_session)
        await repo.create(_make_event(title="A", source="RBI", event_hash="r" * 64))
        await repo.create(_make_event(title="B", source="SEBI", event_hash="s" * 64))
        await db_session.flush()

        filters = EventFilters(source="RBI")
        assert await repo.count(filters) == 1

    async def test_bulk_create(self, db_session) -> None:
        """bulk_create() inserts multiple events and reports counts."""
        repo = EventRepository(db_session)
        events = [
            _make_event(title=f"Bulk {i}", event_hash=f"{'0' * 60}{i:04d}")
            for i in range(3)
        ]
        inserted, duplicates, inserted_events = await repo.bulk_create(events)
        assert inserted == 3
        assert duplicates == 0

    async def test_bulk_create_skips_duplicates(self, db_session) -> None:
        """bulk_create() skips events with existing hashes."""
        repo = EventRepository(db_session)
        event1 = _make_event(title="Original", event_hash="x" * 64)
        await repo.create(event1)
        await db_session.flush()

        events = [
            _make_event(title="Original Dup", event_hash="x" * 64),
            _make_event(title="New One", event_hash="y" * 64),
        ]
        inserted, duplicates, inserted_events = await repo.bulk_create(events)
        assert inserted == 1
        assert duplicates == 1
