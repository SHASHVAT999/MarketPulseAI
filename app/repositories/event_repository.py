"""Repository pattern implementation for Event persistence."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.schemas.event import EventCreate, EventFilters


class EventRepository:
    """Encapsulates all database operations for the Event model.

    All ORM access is confined to this class — routers and services
    interact only via repository methods.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Single-record operations
    # ------------------------------------------------------------------

    async def create(self, event_data: EventCreate) -> Event | None:
        """Insert a single event if it does not already exist.

        Args:
            event_data: The validated event data to persist.

        Returns:
            The created Event, or None if a duplicate was detected.
        """
        if await self.exists(event_data.event_hash):
            return None

        event = Event(**event_data.model_dump())
        self._session.add(event)
        await self._session.flush()
        return event

    async def bulk_create(
        self, events: list[EventCreate]
    ) -> tuple[int, int, list[Event]]:
        """Insert multiple events, skipping duplicates.

        Args:
            events: List of validated event data objects.

        Returns:
            A tuple of (inserted_count, duplicate_count, inserted_events).
        """
        inserted = 0
        duplicates = 0

        inserted_events = []

        # Pre-fetch existing hashes for efficiency
        hashes = [e.event_hash for e in events]
        stmt = select(Event.event_hash).where(Event.event_hash.in_(hashes))
        result = await self._session.execute(stmt)
        existing_hashes: set[str] = {row[0] for row in result.fetchall()}

        for event_data in events:
            if event_data.event_hash in existing_hashes:
                duplicates += 1
                continue

            event = Event(**event_data.model_dump())
            self._session.add(event)
            inserted_events.append(event)
            existing_hashes.add(event_data.event_hash)
            inserted += 1

        if inserted > 0:
            await self._session.flush()

        return inserted, duplicates, inserted_events

    async def exists(self, event_hash: str) -> bool:
        """Check whether an event with the given hash already exists.

        Args:
            event_hash: SHA-256 hash to look up.

        Returns:
            True if a matching event exists.
        """
        stmt = select(Event.id).where(Event.event_hash == event_hash).limit(1)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() is not None

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    async def get(self, event_id: int) -> Event | None:
        """Fetch a single event by primary key.

        Args:
            event_id: The integer primary key.

        Returns:
            The Event or None.
        """
        return await self._session.get(Event, event_id)

    async def list(
        self,
        filters: EventFilters | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Event]:
        """Return a paginated, filtered list of events.

        Args:
            filters: Optional filtering criteria.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            A list of Event model instances.
        """
        stmt = select(Event)
        stmt = self._apply_filters(stmt, filters)

        # Sorting
        sort_col = self._resolve_sort_column(filters)
        if filters and filters.sort_order == "asc":
            stmt = stmt.order_by(sort_col.asc())
        else:
            stmt = stmt.order_by(sort_col.desc())

        stmt = stmt.limit(limit).offset(offset)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def count(self, filters: EventFilters | None = None) -> int:
        """Count events matching the given filters.

        Args:
            filters: Optional filtering criteria.

        Returns:
            The total count.
        """
        stmt = select(func.count(Event.id))
        stmt = self._apply_filters(stmt, filters)
        result = await self._session.execute(stmt)
        return int(result.scalar_one())  # type: ignore[arg-type]

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _apply_filters(stmt, filters: EventFilters | None):  # type: ignore[no-untyped-def]
        """Apply WHERE clauses based on the provided filters."""
        if filters is None:
            return stmt
        if filters.country:
            stmt = stmt.where(Event.country == filters.country)
        if filters.source:
            stmt = stmt.where(Event.source == filters.source)
        if filters.date_from:
            stmt = stmt.where(Event.published_at >= filters.date_from)
        if filters.date_to:
            stmt = stmt.where(Event.published_at <= filters.date_to)
        return stmt

    @staticmethod
    def _resolve_sort_column(filters: EventFilters | None):  # type: ignore[no-untyped-def]
        """Map sort_by string to a SQLAlchemy column."""
        allowed = {
            "published_at": Event.published_at,
            "created_at": Event.created_at,
            "source": Event.source,
            "id": Event.id,
        }
        key = filters.sort_by if filters else "published_at"
        return allowed.get(key, Event.published_at)
