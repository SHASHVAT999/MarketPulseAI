"""Unified Search Service — deterministic search across the domain.

Aggregates results from companies, events, sectors, and topics.
Ranks by match quality: exact > prefix > alias > partial > fuzzy.

No LLM calls. No external search engines. Uses rapidfuzz (already a
project dependency) for fuzzy matching on bounded taxonomy tables.
"""

from rapidfuzz import fuzz
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.intelligence import Company
from app.repositories.search_repository import SearchRepository
from app.schemas.search import SearchResponse, SearchResult


class SearchService:
    """Reusable search service callable internally without API routes.

    Usage:
        async with session_factory() as session:
            svc = SearchService(session)
            results = await svc.search("Reliance", limit=20)
    """

    def __init__(self, session: AsyncSession) -> None:
        self._repo = SearchRepository(session)

    async def search(
        self,
        query: str,
        limit: int = 20,
        types: list[str] | None = None,
    ) -> SearchResponse:
        """Search across companies, events, sectors, and topics.

        Args:
            query: The search string.
            limit: Maximum total results to return.
            types: Optional filter — subset of
                   ["company", "event", "sector", "topic"].
                   None means search all types.

        Returns:
            SearchResponse with ranked results.
        """
        query = query.strip()
        if not query:
            return SearchResponse(query=query, results=[], total=0)

        allowed = set(types) if types else {"company", "event", "sector", "topic"}

        all_results: list[SearchResult] = []

        # Per-type limit slightly higher than final limit to allow
        # cross-type ranking to work well.
        per_type_limit = max(limit, 20)

        if "company" in allowed:
            all_results.extend(await self._search_companies(query, per_type_limit))

        if "sector" in allowed:
            all_results.extend(await self._search_sectors(query, per_type_limit))

        if "topic" in allowed:
            all_results.extend(await self._search_topics(query, per_type_limit))

        if "event" in allowed:
            all_results.extend(await self._search_events(query, per_type_limit))

        # Sort by relevance descending, then by title alphabetically
        all_results.sort(key=lambda r: (-r.relevance, r.title))

        # Trim to requested limit
        trimmed = all_results[:limit]

        return SearchResponse(
            query=query,
            results=trimmed,
            total=len(trimmed),
        )

    # ------------------------------------------------------------------
    # Per-type search with scoring
    # ------------------------------------------------------------------

    async def _search_companies(self, query: str, limit: int) -> list[SearchResult]:
        """Search companies with DB LIKE + Python-side alias/fuzzy matching."""
        lower_q = query.lower()
        results: list[SearchResult] = []
        seen_ids: set[int] = set()

        # 1. DB LIKE matches (name + ticker)
        db_matches = await self._repo.search_companies(query, limit)
        for comp in db_matches:
            score = self._score_company(comp, lower_q)
            results.append(
                SearchResult(
                    type="company",
                    id=comp.id,
                    title=comp.name,
                    subtitle=comp.ticker,
                    relevance=score,
                )
            )
            seen_ids.add(comp.id)

        # 2. Alias matches (Python-side for portability)
        alias_companies = await self._repo.get_all_companies_with_aliases()
        for comp in alias_companies:
            if comp.id in seen_ids:
                continue
            if comp.aliases:
                for alias in comp.aliases:
                    if lower_q in alias.lower():
                        score = self._score_text(alias.lower(), lower_q, base=0.75)
                        results.append(
                            SearchResult(
                                type="company",
                                id=comp.id,
                                title=comp.name,
                                subtitle=f"{comp.ticker} (alias: {alias})",
                                relevance=score,
                            )
                        )
                        seen_ids.add(comp.id)
                        break

        # 3. Fuzzy matches on companies not yet matched
        if len(results) < 5:
            for comp in alias_companies:
                if comp.id in seen_ids:
                    continue
                ratio = fuzz.WRatio(lower_q, comp.name.lower())
                if ratio >= 75:
                    results.append(
                        SearchResult(
                            type="company",
                            id=comp.id,
                            title=comp.name,
                            subtitle=comp.ticker,
                            relevance=round(ratio / 100 * 0.5, 3),
                        )
                    )
                    seen_ids.add(comp.id)

        return results

    async def _search_sectors(self, query: str, limit: int) -> list[SearchResult]:
        """Search sectors with scoring."""
        lower_q = query.lower()
        db_matches = await self._repo.search_sectors(query, limit)
        results: list[SearchResult] = []

        for sector in db_matches:
            score = self._score_text(sector.name.lower(), lower_q)
            results.append(
                SearchResult(
                    type="sector",
                    id=sector.id,
                    title=sector.name,
                    subtitle=sector.country or "",
                    relevance=score,
                )
            )
        return results

    async def _search_topics(self, query: str, limit: int) -> list[SearchResult]:
        """Search topics with scoring."""
        lower_q = query.lower()
        db_matches = await self._repo.search_topics(query, limit)
        results: list[SearchResult] = []

        for topic in db_matches:
            score = self._score_text(topic.name.lower(), lower_q)
            results.append(
                SearchResult(
                    type="topic",
                    id=topic.id,
                    title=topic.name,
                    subtitle=topic.description or "",
                    relevance=score,
                )
            )
        return results

    async def _search_events(self, query: str, limit: int) -> list[SearchResult]:
        """Search events by title with scoring."""
        lower_q = query.lower()
        db_matches = await self._repo.search_events(query, limit)
        results: list[SearchResult] = []

        for event in db_matches:
            score = self._score_text(event.title.lower(), lower_q, base=0.5)
            results.append(
                SearchResult(
                    type="event",
                    id=event.id,
                    title=event.title,
                    subtitle=event.source,
                    relevance=score,
                )
            )
        return results

    # ------------------------------------------------------------------
    # Scoring helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _score_text(text: str, query: str, base: float = 0.6) -> float:
        """Score a text match against a query.

        Scoring tiers:
        - 1.0:  exact match (text == query)
        - 0.95: text starts with query (prefix match)
        - 0.85: query found as a whole word boundary
        - base:  query found as substring (contains)
        """
        if text == query:
            return 1.0
        if text.startswith(query):
            return 0.95
        # Word-boundary check: "oil" in "Oil & Gas" but not "coil"
        words = text.replace("&", " ").split()
        if any(w.startswith(query) for w in words):
            return 0.85
        return base

    @staticmethod
    def _score_company(comp: Company, query: str) -> float:
        """Score a company match with ticker awareness.

        Tiers:
        - 1.0:  exact name or ticker match
        - 0.95: name starts with query
        - 0.9:  ticker starts with query
        - 0.7:  substring match in name
        """
        name_lower = comp.name.lower()
        ticker_lower = comp.ticker.lower()

        if name_lower == query or ticker_lower == query:
            return 1.0
        if name_lower.startswith(query):
            return 0.95
        if ticker_lower.startswith(query):
            return 0.9
        # Substring
        return 0.7
