"""Repository pattern implementation for Company-centric queries.

Follows the same AsyncSession-injection pattern as EventRepository.
All ORM access for Company Intelligence is confined to this class.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.intelligence import Company, EventCompany
from app.models.reasoning import ReasoningOutput


class CompanyRepository:
    """Encapsulates all database operations for Company Intelligence.

    Provides company lookup (by name, ticker, alias) and aggregation
    queries for linked events and reasoning payloads.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Company lookup
    # ------------------------------------------------------------------

    async def get_all_companies(self) -> list[Company]:
        """Fetch all companies (used for in-memory resolution caches)."""
        stmt = select(Company)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def find_by_id(self, company_id: int) -> Company | None:
        """Fetch a single company by primary key."""
        return await self._session.get(Company, company_id)

    async def find_by_ticker(self, ticker: str) -> Company | None:
        """Fetch a company by its ticker symbol (case-insensitive)."""
        stmt = select(Company).where(func.lower(Company.ticker) == ticker.lower())
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def find_by_ticker_and_exchange(
        self, ticker: str, exchange: str
    ) -> Company | None:
        """Fetch a company by its ticker and exchange."""
        stmt = select(Company).where(
            func.lower(Company.ticker) == ticker.lower(),
            func.lower(Company.exchange) == exchange.lower(),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def find_by_name(self, name: str) -> Company | None:
        """Find a company by name, ticker, or alias (case-insensitive).

        Search priority:
        1. Exact name match (case-insensitive)
        2. Exact ticker match (case-insensitive)
        3. Alias match (Python-side, since JSON array querying
           varies across SQLite/PostgreSQL)
        """
        lower_name = name.lower()

        # 1. Exact name match
        stmt = select(Company).where(func.lower(Company.name) == lower_name)
        result = await self._session.execute(stmt)
        company = result.scalar_one_or_none()
        if company:
            return company

        # 2. Ticker match
        stmt = select(Company).where(func.lower(Company.ticker) == lower_name)
        result = await self._session.execute(stmt)
        company = result.scalar_one_or_none()
        if company:
            return company

        # 3. Alias search — fetch all companies and check aliases Python-side
        # This is acceptable because the companies table is a bounded taxonomy
        stmt = select(Company).where(Company.aliases.isnot(None))
        result = await self._session.execute(stmt)
        all_with_aliases = result.scalars().all()

        for comp in all_with_aliases:
            if comp.aliases:
                for alias in comp.aliases:
                    if alias.lower() == lower_name:
                        return comp

        return None

    async def upsert_company(
        self,
        ticker: str,
        name: str,
        isin: str | None,
        exchange: str,
        aliases: list[str],
    ) -> tuple[Company, bool]:
        """Upsert a company by its ticker symbol.

        Args:
            ticker: The unique ticker symbol (used as identity).
            name: Company name.
            isin: The ISIN number (optional).
            exchange: Exchange string (e.g., 'NSE').
            aliases: Generated aliases list.

        Returns:
            Tuple of (Company, bool) where bool is True if a new record was inserted.
        """
        company = await self.find_by_ticker_and_exchange(ticker, exchange)

        if company:
            # Update existing
            company.name = name
            if isin:
                company.isin = isin
            # Don't overwrite existing valid ISIN with None or empty

            company.exchange = exchange
            company.aliases = aliases
            return company, False

        # Insert new
        company = Company(
            ticker=ticker.upper(),
            name=name,
            isin=isin,
            exchange=exchange,
            aliases=aliases,
            country="India",  # Defaulting to India for NSE
        )
        self._session.add(company)
        return company, True

    # ------------------------------------------------------------------
    # Event aggregation & linking
    # ------------------------------------------------------------------

    async def get_event_company(
        self, event_id: int, company_id: int
    ) -> EventCompany | None:
        """Check if an EventCompany link already exists."""
        stmt = select(EventCompany).where(
            EventCompany.event_id == event_id, EventCompany.company_id == company_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    def create_event_company(
        self, event_id: int, company_id: int, confidence: str, reason: str | None = None
    ) -> EventCompany:
        """Create a new EventCompany link."""
        link = EventCompany(
            event_id=event_id,
            company_id=company_id,
            confidence=confidence,
            reason=reason,
        )
        self._session.add(link)
        return link

    async def get_linked_events(
        self,
        company_id: int,
        days_back: int = 30,
        limit: int = 50,
    ) -> list[tuple[Event, EventCompany]]:
        """Fetch events linked to a company, newest first.

        Args:
            company_id: The company primary key.
            days_back: Only include events from the last N days.
                       Set to 0 for no time filter.
            limit: Maximum number of events to return.

        Returns:
            List of (Event, EventCompany) tuples ordered by
            published_at descending.
        """
        stmt = (
            select(Event, EventCompany)
            .join(EventCompany, EventCompany.event_id == Event.id)
            .where(EventCompany.company_id == company_id)
        )

        if days_back > 0:
            cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
            stmt = stmt.where(
                or_(
                    Event.published_at >= cutoff,
                    Event.published_at.is_(None),
                )
            )

        stmt = stmt.order_by(Event.published_at.desc()).limit(limit)
        result = await self._session.execute(stmt)
        return [(row[0], row[1]) for row in result.all()]

    async def get_reasoning_for_events(
        self, event_ids: list[int]
    ) -> dict[int, ReasoningOutput]:
        """Batch-fetch the latest reasoning output for each event.

        Args:
            event_ids: List of event primary keys.

        Returns:
            Dict mapping event_id -> ReasoningOutput (latest per event).
        """
        if not event_ids:
            return {}

        # Fetch all reasoning outputs for these events, newest first
        stmt = (
            select(ReasoningOutput)
            .where(ReasoningOutput.event_id.in_(event_ids))
            .order_by(ReasoningOutput.created_at.desc())
        )
        result = await self._session.execute(stmt)
        rows = result.scalars().all()

        # Keep only the latest reasoning per event
        reasoning_map: dict[int, ReasoningOutput] = {}
        for row in rows:
            if row.event_id not in reasoning_map:
                reasoning_map[row.event_id] = row

        return reasoning_map
