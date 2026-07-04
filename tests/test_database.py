"""Tests for database constraints and insertion behavior."""

from datetime import datetime, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.event import Event


@pytest.mark.asyncio
class TestDatabaseInsertion:
    """Test SQLAlchemy model constraints at the database level."""

    async def test_insert_event(self, db_session) -> None:
        """Insert a valid event record."""
        event = Event(
            uuid="550e8400-e29b-41d4-a716-446655440000",
            title="Test Event",
            summary="Summary",
            source="RBI",
            country="India",
            event_hash="a" * 64,
            fetched_at=datetime.now(timezone.utc),
        )
        db_session.add(event)
        await db_session.flush()
        assert event.id is not None

    async def test_uuid_auto_generated(self, db_session) -> None:
        """UUID is auto-generated if not provided."""
        event = Event(
            title="Auto UUID",
            source="RBI",
            event_hash="b" * 64,
            fetched_at=datetime.now(timezone.utc),
        )
        db_session.add(event)
        await db_session.flush()
        assert event.uuid is not None
        assert len(event.uuid) == 36

    async def test_duplicate_hash_raises(self, db_session) -> None:
        """Inserting two events with the same hash violates unique constraint."""
        e1 = Event(
            title="First",
            source="RBI",
            event_hash="c" * 64,
            fetched_at=datetime.now(timezone.utc),
        )
        e2 = Event(
            title="Second",
            source="SEBI",
            event_hash="c" * 64,
            fetched_at=datetime.now(timezone.utc),
        )
        db_session.add(e1)
        await db_session.flush()

        db_session.add(e2)
        with pytest.raises(IntegrityError):
            await db_session.flush()

    async def test_duplicate_uuid_raises(self, db_session) -> None:
        """Inserting two events with the same UUID violates unique constraint."""
        shared_uuid = "550e8400-e29b-41d4-a716-446655440099"
        e1 = Event(
            uuid=shared_uuid,
            title="First",
            source="RBI",
            event_hash="d" * 64,
            fetched_at=datetime.now(timezone.utc),
        )
        e2 = Event(
            uuid=shared_uuid,
            title="Second",
            source="SEBI",
            event_hash="e" * 64,
            fetched_at=datetime.now(timezone.utc),
        )
        db_session.add(e1)
        await db_session.flush()

        db_session.add(e2)
        with pytest.raises(IntegrityError):
            await db_session.flush()

    async def test_query_by_source(self, db_session) -> None:
        """Query events by source name."""
        for i, src in enumerate(["RBI", "SEBI", "RBI"]):
            db_session.add(
                Event(
                    title=f"Event {i}",
                    source=src,
                    event_hash=f"{'0' * 60}{i:04d}",
                    fetched_at=datetime.now(timezone.utc),
                )
            )
        await db_session.flush()

        stmt = select(Event).where(Event.source == "RBI")
        result = await db_session.execute(stmt)
        rbi_events = result.scalars().all()
        assert len(rbi_events) == 2
