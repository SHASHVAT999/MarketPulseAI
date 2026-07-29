"""Repository for search queries across companies, events, sectors, and topics.

Encapsulates all search-related DB access. Each method returns raw ORM
objects — the service layer converts them to SearchResult schemas.
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.intelligence import Company, Sector, Topic


class SearchRepository:
    """Database queries for unified search."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Companies
    # ------------------------------------------------------------------

    async def search_companies(self, query: str, limit: int = 20) -> list[Company]:
        """Search companies by name or ticker (case-insensitive prefix + contains).

        Alias matching is done Python-side since JSON array querying
        varies across SQLite/PostgreSQL.
        """
        lower_q = query.lower()
        pattern = f"%{lower_q}%"

        stmt = (
            select(Company)
            .where(
                func.lower(Company.name).like(pattern)
                | func.lower(Company.ticker).like(pattern)
            )
            .order_by(Company.name)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_companies_with_aliases(self) -> list[Company]:
        """Fetch all companies that have aliases defined."""
        stmt = select(Company).where(Company.aliases.isnot(None))
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    async def search_events(self, query: str, limit: int = 20) -> list[Event]:
        """Search events by title (case-insensitive contains)."""
        pattern = f"%{query.lower()}%"

        stmt = (
            select(Event)
            .where(func.lower(Event.title).like(pattern))
            .order_by(Event.published_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    # ------------------------------------------------------------------
    # Sectors
    # ------------------------------------------------------------------

    async def search_sectors(self, query: str, limit: int = 20) -> list[Sector]:
        """Search sectors by name (case-insensitive prefix + contains)."""
        pattern = f"%{query.lower()}%"

        stmt = (
            select(Sector)
            .where(func.lower(Sector.name).like(pattern))
            .order_by(Sector.name)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    # ------------------------------------------------------------------
    # Topics
    # ------------------------------------------------------------------

    async def search_topics(self, query: str, limit: int = 20) -> list[Topic]:
        """Search topics by name (case-insensitive contains)."""
        pattern = f"%{query.lower()}%"

        stmt = (
            select(Topic)
            .where(func.lower(Topic.name).like(pattern))
            .order_by(Topic.name)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
