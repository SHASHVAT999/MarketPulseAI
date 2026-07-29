"""Tests for the Unified Search domain layer.

Covers:
- SearchRepository: per-type DB queries
- SearchService: aggregation, ranking, scoring, filtering
"""

import pytest

from app.models.event import Event
from app.models.intelligence import Company, Sector, Topic
from app.repositories.search_repository import SearchRepository
from app.schemas.search import SearchResponse
from app.services.search_service import SearchService

# ======================================================================
# Helpers
# ======================================================================


async def _seed_company(
    session,
    ticker: str = "RELIANCE",
    name: str = "Reliance Industries",
    aliases: list[str] | None = None,
) -> Company:
    comp = Company(ticker=ticker, name=name, aliases=aliases or [], country="India")
    session.add(comp)
    await session.flush()
    return comp


async def _seed_sector(session, name: str = "Banking") -> Sector:
    sector = Sector(name=name)
    session.add(sector)
    await session.flush()
    return sector


async def _seed_topic(
    session, name: str = "Interest Rates", description: str = ""
) -> Topic:
    topic = Topic(name=name, description=description or None)
    session.add(topic)
    await session.flush()
    return topic


async def _seed_event(
    session,
    title: str = "Fed hikes rates",
    source: str = "Reuters",
    event_hash: str = "h1",
) -> Event:
    event = Event(title=title, source=source, country="US", event_hash=event_hash)
    session.add(event)
    await session.flush()
    return event


# ======================================================================
# SearchRepository Tests
# ======================================================================


class TestSearchRepository:
    @pytest.mark.asyncio
    async def test_search_companies_by_name(self, db_session):
        await _seed_company(db_session, name="Reliance Industries")
        await _seed_company(db_session, ticker="TCS", name="TCS Ltd")
        await db_session.commit()

        repo = SearchRepository(db_session)
        results = await repo.search_companies("reliance")
        assert len(results) == 1
        assert results[0].name == "Reliance Industries"

    @pytest.mark.asyncio
    async def test_search_companies_by_ticker(self, db_session):
        await _seed_company(db_session, ticker="TCS", name="TCS Ltd")
        await db_session.commit()

        repo = SearchRepository(db_session)
        results = await repo.search_companies("tcs")
        assert len(results) == 1

    @pytest.mark.asyncio
    async def test_search_companies_no_match(self, db_session):
        await _seed_company(db_session)
        await db_session.commit()

        repo = SearchRepository(db_session)
        results = await repo.search_companies("zzzzz")
        assert results == []

    @pytest.mark.asyncio
    async def test_search_events_by_title(self, db_session):
        await _seed_event(db_session, title="RBI cuts repo rate", event_hash="e1")
        await _seed_event(db_session, title="Oil prices surge", event_hash="e2")
        await db_session.commit()

        repo = SearchRepository(db_session)
        results = await repo.search_events("repo rate")
        assert len(results) == 1
        assert "repo rate" in results[0].title.lower()

    @pytest.mark.asyncio
    async def test_search_sectors(self, db_session):
        await _seed_sector(db_session, name="Banking")
        await _seed_sector(db_session, name="Technology")
        await db_session.commit()

        repo = SearchRepository(db_session)
        results = await repo.search_sectors("bank")
        assert len(results) == 1
        assert results[0].name == "Banking"

    @pytest.mark.asyncio
    async def test_search_topics(self, db_session):
        await _seed_topic(db_session, name="Interest Rates")
        await _seed_topic(db_session, name="Inflation")
        await db_session.commit()

        repo = SearchRepository(db_session)
        results = await repo.search_topics("interest")
        assert len(results) == 1
        assert results[0].name == "Interest Rates"


# ======================================================================
# SearchService Tests
# ======================================================================


class TestSearchService:
    @pytest.mark.asyncio
    async def test_empty_query(self, db_session):
        svc = SearchService(db_session)
        result = await svc.search("")
        assert isinstance(result, SearchResponse)
        assert result.total == 0

    @pytest.mark.asyncio
    async def test_whitespace_query(self, db_session):
        svc = SearchService(db_session)
        result = await svc.search("   ")
        assert result.total == 0

    @pytest.mark.asyncio
    async def test_search_finds_company(self, db_session):
        await _seed_company(db_session, name="Reliance Industries", ticker="RELIANCE")
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("Reliance")
        assert result.total >= 1
        company_results = [r for r in result.results if r.type == "company"]
        assert len(company_results) >= 1
        assert company_results[0].title == "Reliance Industries"

    @pytest.mark.asyncio
    async def test_search_finds_sector(self, db_session):
        await _seed_sector(db_session, name="Banking")
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("Banking")
        sector_results = [r for r in result.results if r.type == "sector"]
        assert len(sector_results) == 1
        assert sector_results[0].title == "Banking"

    @pytest.mark.asyncio
    async def test_search_finds_topic(self, db_session):
        await _seed_topic(db_session, name="Interest Rates")
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("Interest")
        topic_results = [r for r in result.results if r.type == "topic"]
        assert len(topic_results) == 1

    @pytest.mark.asyncio
    async def test_search_finds_event(self, db_session):
        await _seed_event(
            db_session, title="Iran oil sanctions tighten", event_hash="iran1"
        )
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("Iran")
        event_results = [r for r in result.results if r.type == "event"]
        assert len(event_results) >= 1

    @pytest.mark.asyncio
    async def test_cross_type_results(self, db_session):
        """Search for 'Oil' should match events, sectors, and topics."""
        await _seed_event(
            db_session, title="Oil prices surge on OPEC cuts", event_hash="oil1"
        )
        await _seed_sector(db_session, name="Oil & Gas")
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("Oil")
        types_found = {r.type for r in result.results}
        assert "event" in types_found
        assert "sector" in types_found

    @pytest.mark.asyncio
    async def test_results_sorted_by_relevance(self, db_session):
        await _seed_company(db_session, ticker="TCS", name="TCS Ltd")
        await _seed_event(
            db_session, title="TCS reports strong Q2 earnings", event_hash="tcs1"
        )
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("TCS")
        assert result.total >= 2
        # Relevance should be descending
        scores = [r.relevance for r in result.results]
        assert scores == sorted(scores, reverse=True)

    @pytest.mark.asyncio
    async def test_exact_match_ranks_highest(self, db_session):
        await _seed_sector(db_session, name="Banking")
        await _seed_sector(db_session, name="Investment Banking")
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("banking")
        sector_results = [r for r in result.results if r.type == "sector"]
        assert len(sector_results) == 2
        # "Banking" (exact) should rank above "Investment Banking" (contains)
        assert sector_results[0].title == "Banking"

    @pytest.mark.asyncio
    async def test_alias_matching(self, db_session):
        await _seed_company(
            db_session,
            name="Reliance Industries",
            ticker="RELIANCE",
            aliases=["RIL", "Reliance"],
        )
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("RIL")
        company_results = [r for r in result.results if r.type == "company"]
        assert len(company_results) >= 1
        assert company_results[0].title == "Reliance Industries"

    @pytest.mark.asyncio
    async def test_type_filtering(self, db_session):
        await _seed_company(db_session, name="Reliance Industries")
        await _seed_event(db_session, title="Reliance Q3 earnings", event_hash="rf1")
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("Reliance", types=["company"])
        assert all(r.type == "company" for r in result.results)

    @pytest.mark.asyncio
    async def test_limit_respected(self, db_session):
        for i in range(10):
            await _seed_event(db_session, title=f"Oil event {i}", event_hash=f"lim{i}")
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("Oil", limit=3)
        assert result.total <= 3

    @pytest.mark.asyncio
    async def test_no_results(self, db_session):
        svc = SearchService(db_session)
        result = await svc.search("xyzzyzzyxyz")
        assert result.total == 0
        assert result.results == []

    @pytest.mark.asyncio
    async def test_case_insensitive(self, db_session):
        await _seed_company(db_session, name="HDFC Bank", ticker="HDFC")
        await db_session.commit()

        svc = SearchService(db_session)
        result = await svc.search("hdfc")
        company_results = [r for r in result.results if r.type == "company"]
        assert len(company_results) >= 1


# ======================================================================
# Scoring Helper Tests
# ======================================================================


class TestScoring:
    def test_exact_match_score(self):
        assert SearchService._score_text("banking", "banking") == 1.0

    def test_prefix_match_score(self):
        assert SearchService._score_text("banking sector", "banking") == 0.95

    def test_word_boundary_score(self):
        # "oil & gas" starts with "oil" so prefix match (0.95) wins
        assert SearchService._score_text("oil & gas", "oil") == 0.95

    def test_word_boundary_non_prefix(self):
        # "Natural Gas & Oil" — "oil" is a word but not a prefix
        assert SearchService._score_text("natural gas & oil", "oil") == 0.85

    def test_contains_score(self):
        # "banking" is a word start in "investment banking"
        score = SearchService._score_text("investment banking", "banking")
        assert score == 0.85

    def test_company_exact_name(self):
        comp = Company(id=1, ticker="RELIANCE", name="Reliance Industries", aliases=[])
        assert SearchService._score_company(comp, "reliance industries") == 1.0

    def test_company_exact_ticker(self):
        comp = Company(id=1, ticker="TCS", name="TCS Ltd", aliases=[])
        assert SearchService._score_company(comp, "tcs") == 1.0

    def test_company_prefix_name(self):
        comp = Company(id=1, ticker="RELIANCE", name="Reliance Industries", aliases=[])
        # "reliance" == ticker.lower() so it's an exact ticker match (1.0)
        assert SearchService._score_company(comp, "reliance") == 1.0

    def test_company_prefix_ticker(self):
        comp = Company(id=1, ticker="RELIANCE", name="Reliance Industries", aliases=[])
        # "rel" is a prefix of name.lower() "reliance industries"
        assert SearchService._score_company(comp, "rel") == 0.95

    def test_company_substring(self):
        comp = Company(id=1, ticker="HDFC", name="HDFC Bank", aliases=[])
        assert SearchService._score_company(comp, "bank") == 0.7
