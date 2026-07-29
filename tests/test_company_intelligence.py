"""Tests for the Company Intelligence domain layer.

Covers:
- CompanyRepository: lookup by name/ticker/alias, event aggregation
- CompanyIntelligenceService: full aggregation, edge cases, assessment logic
"""

import pytest

from app.models.event import Event
from app.models.intelligence import Company, EventCompany
from app.models.reasoning import ReasoningOutput
from app.repositories.company_repository import CompanyRepository
from app.schemas.company_intelligence import CompanyIntelligence
from app.services.company_intelligence.company_intelligence_service import (
    CompanyIntelligenceService,
)

# ======================================================================
# Helpers
# ======================================================================


async def _seed_company(
    session,
    ticker: str = "RELIANCE",
    name: str = "Reliance Industries",
    aliases: list[str] | None = None,
    sector_id: int | None = None,
) -> Company:
    comp = Company(
        ticker=ticker,
        name=name,
        aliases=aliases or [],
        sector_id=sector_id,
        country="India",
        exchange="NSE",
    )
    session.add(comp)
    await session.flush()
    return comp


async def _seed_event(
    session,
    title: str = "Test event",
    source: str = "TestSource",
    event_hash: str = "hash1",
) -> Event:
    event = Event(
        title=title,
        source=source,
        country="India",
        event_hash=event_hash,
    )
    session.add(event)
    await session.flush()
    return event


async def _link_event_to_company(
    session,
    event_id: int,
    company_id: int,
    confidence: str = "exact_match",
) -> EventCompany:
    link = EventCompany(
        event_id=event_id,
        company_id=company_id,
        confidence=confidence,
        reason="Test linkage",
    )
    session.add(link)
    await session.flush()
    return link


async def _seed_reasoning(
    session,
    event_id: int,
    payload: dict | None = None,
) -> ReasoningOutput:
    reasoning = ReasoningOutput(
        event_id=event_id,
        summary="Test summary",
        market_interpretation="Test interpretation",
        payload=payload or {},
    )
    session.add(reasoning)
    await session.flush()
    return reasoning


# ======================================================================
# CompanyRepository Tests
# ======================================================================


class TestCompanyRepository:
    @pytest.mark.asyncio
    async def test_find_by_id(self, db_session):
        comp = await _seed_company(db_session)
        await db_session.commit()

        repo = CompanyRepository(db_session)
        found = await repo.find_by_id(comp.id)
        assert found is not None
        assert found.name == "Reliance Industries"

    @pytest.mark.asyncio
    async def test_find_by_id_not_found(self, db_session):
        repo = CompanyRepository(db_session)
        found = await repo.find_by_id(9999)
        assert found is None

    @pytest.mark.asyncio
    async def test_find_by_ticker(self, db_session):
        await _seed_company(db_session, ticker="RELIANCE")
        await db_session.commit()

        repo = CompanyRepository(db_session)
        found = await repo.find_by_ticker("RELIANCE")
        assert found is not None
        assert found.ticker == "RELIANCE"

    @pytest.mark.asyncio
    async def test_find_by_ticker_case_insensitive(self, db_session):
        await _seed_company(db_session, ticker="RELIANCE")
        await db_session.commit()

        repo = CompanyRepository(db_session)
        found = await repo.find_by_ticker("reliance")
        assert found is not None

    @pytest.mark.asyncio
    async def test_find_by_name_exact(self, db_session):
        await _seed_company(db_session, name="Reliance Industries")
        await db_session.commit()

        repo = CompanyRepository(db_session)
        found = await repo.find_by_name("Reliance Industries")
        assert found is not None
        assert found.name == "Reliance Industries"

    @pytest.mark.asyncio
    async def test_find_by_name_case_insensitive(self, db_session):
        await _seed_company(db_session, name="Reliance Industries")
        await db_session.commit()

        repo = CompanyRepository(db_session)
        found = await repo.find_by_name("reliance industries")
        assert found is not None

    @pytest.mark.asyncio
    async def test_find_by_name_via_ticker(self, db_session):
        await _seed_company(db_session, ticker="RELIANCE", name="Reliance Industries")
        await db_session.commit()

        repo = CompanyRepository(db_session)
        found = await repo.find_by_name("RELIANCE")
        assert found is not None
        assert found.name == "Reliance Industries"

    @pytest.mark.asyncio
    async def test_find_by_name_via_alias(self, db_session):
        await _seed_company(
            db_session,
            name="Reliance Industries",
            aliases=["RIL", "Reliance"],
        )
        await db_session.commit()

        repo = CompanyRepository(db_session)
        found = await repo.find_by_name("RIL")
        assert found is not None
        assert found.name == "Reliance Industries"

    @pytest.mark.asyncio
    async def test_find_by_name_not_found(self, db_session):
        repo = CompanyRepository(db_session)
        found = await repo.find_by_name("Nonexistent Corp")
        assert found is None

    @pytest.mark.asyncio
    async def test_get_linked_events(self, db_session):
        comp = await _seed_company(db_session)
        e1 = await _seed_event(db_session, title="Event 1", event_hash="h1")
        e2 = await _seed_event(db_session, title="Event 2", event_hash="h2")
        await _link_event_to_company(db_session, e1.id, comp.id)
        await _link_event_to_company(db_session, e2.id, comp.id)
        await db_session.commit()

        repo = CompanyRepository(db_session)
        pairs = await repo.get_linked_events(comp.id, days_back=0)
        assert len(pairs) == 2
        # Each pair is (Event, EventCompany)
        assert all(isinstance(p[0], Event) for p in pairs)
        assert all(isinstance(p[1], EventCompany) for p in pairs)

    @pytest.mark.asyncio
    async def test_get_linked_events_empty(self, db_session):
        comp = await _seed_company(db_session)
        await db_session.commit()

        repo = CompanyRepository(db_session)
        pairs = await repo.get_linked_events(comp.id, days_back=0)
        assert pairs == []

    @pytest.mark.asyncio
    async def test_get_reasoning_for_events(self, db_session):
        e1 = await _seed_event(db_session, event_hash="r1")
        await _seed_reasoning(db_session, e1.id, payload={"confidence": 85})
        await db_session.commit()

        repo = CompanyRepository(db_session)
        reasoning_map = await repo.get_reasoning_for_events([e1.id])
        assert e1.id in reasoning_map
        assert reasoning_map[e1.id].payload == {"confidence": 85}

    @pytest.mark.asyncio
    async def test_get_reasoning_for_events_empty(self, db_session):
        repo = CompanyRepository(db_session)
        reasoning_map = await repo.get_reasoning_for_events([])
        assert reasoning_map == {}


# ======================================================================
# CompanyIntelligenceService Tests
# ======================================================================


class TestCompanyIntelligenceService:
    @pytest.mark.asyncio
    async def test_company_not_found(self, db_session):
        svc = CompanyIntelligenceService(db_session)
        result = await svc.get_company_intelligence("Nonexistent Corp")
        assert result is None

    @pytest.mark.asyncio
    async def test_company_no_events(self, db_session):
        await _seed_company(db_session)
        await db_session.commit()

        svc = CompanyIntelligenceService(db_session)
        result = await svc.get_company_intelligence("Reliance Industries")
        assert result is not None
        assert result.event_count == 0
        assert result.company.name == "Reliance Industries"
        assert result.overall_assessment == "Neutral"

    @pytest.mark.asyncio
    async def test_full_aggregation_with_reasoning(self, db_session):
        comp = await _seed_company(
            db_session,
            name="Reliance Industries",
            ticker="RELIANCE",
        )
        event = await _seed_event(
            db_session,
            title="Oil prices surge benefits Reliance",
            event_hash="full1",
        )
        await _link_event_to_company(db_session, event.id, comp.id)
        await _seed_reasoning(
            db_session,
            event.id,
            payload={
                "market_outlook": "Bullish",
                "confidence": 80,
                "biggest_takeaway": "Reliance benefits from oil surge.",
                "positive_companies": ["Reliance Industries"],
                "negative_companies": [],
                "neutral_companies": [],
                "affected_sectors": ["Energy", "Oil & Gas"],
                "things_to_watch": ["OPEC meeting", "Crude inventory data"],
                "opportunities": [
                    {"description": "Higher refining margins", "impact": "High"}
                ],
                "risks": [{"description": "Regulatory headwinds", "impact": "Low"}],
            },
        )
        await db_session.commit()

        svc = CompanyIntelligenceService(db_session)
        result = await svc.get_company_intelligence("Reliance Industries", days_back=0)

        assert result is not None
        assert isinstance(result, CompanyIntelligence)
        assert result.event_count == 1
        assert result.company.name == "Reliance Industries"

        # Check active events
        assert len(result.active_events) == 1
        assert result.active_events[0].market_outlook == "Bullish"
        assert result.active_events[0].impact_direction == "positive"

        # Check drivers
        assert len(result.positive_drivers) > 0
        assert any(
            "refining margins" in d.description.lower() for d in result.positive_drivers
        )

        # Check sectors
        assert "Energy" in result.affected_sectors
        assert "Oil & Gas" in result.affected_sectors

        # Check watch items
        assert "OPEC meeting" in result.things_to_watch

        # Check confidence
        assert result.confidence == 80.0

    @pytest.mark.asyncio
    async def test_no_reasoning_data(self, db_session):
        """Events linked but no AI reasoning produced yet."""
        comp = await _seed_company(db_session)
        event = await _seed_event(db_session, event_hash="noreason1")
        await _link_event_to_company(db_session, event.id, comp.id)
        await db_session.commit()

        svc = CompanyIntelligenceService(db_session)
        result = await svc.get_company_intelligence("Reliance Industries", days_back=0)

        assert result is not None
        assert result.event_count == 1
        assert result.active_events[0].impact_direction == "neutral"
        assert result.overall_assessment == "Neutral"
        assert result.confidence == 0.0

    @pytest.mark.asyncio
    async def test_overall_assessment_bullish(self, db_session):
        comp = await _seed_company(db_session)

        for i in range(4):
            event = await _seed_event(
                db_session, title=f"Positive event {i}", event_hash=f"bull{i}"
            )
            await _link_event_to_company(db_session, event.id, comp.id)
            await _seed_reasoning(
                db_session,
                event.id,
                payload={
                    "positive_companies": ["Reliance Industries"],
                    "negative_companies": [],
                    "confidence": 85,
                    "opportunities": [
                        {"description": f"Opportunity {i}", "impact": "High"}
                    ],
                    "risks": [],
                    "biggest_takeaway": f"Positive takeaway {i}",
                },
            )

        await db_session.commit()

        svc = CompanyIntelligenceService(db_session)
        result = await svc.get_company_intelligence("Reliance Industries", days_back=0)

        assert result is not None
        assert result.overall_assessment == "Bullish"
        assert len(result.positive_drivers) > len(result.negative_drivers)

    @pytest.mark.asyncio
    async def test_overall_assessment_bearish(self, db_session):
        comp = await _seed_company(db_session)

        for i in range(4):
            event = await _seed_event(
                db_session, title=f"Negative event {i}", event_hash=f"bear{i}"
            )
            await _link_event_to_company(db_session, event.id, comp.id)
            await _seed_reasoning(
                db_session,
                event.id,
                payload={
                    "positive_companies": [],
                    "negative_companies": ["Reliance Industries"],
                    "confidence": 70,
                    "opportunities": [],
                    "risks": [{"description": f"Risk {i}", "impact": "High"}],
                    "biggest_takeaway": f"Negative takeaway {i}",
                },
            )

        await db_session.commit()

        svc = CompanyIntelligenceService(db_session)
        result = await svc.get_company_intelligence("Reliance Industries", days_back=0)

        assert result is not None
        assert result.overall_assessment == "Bearish"
        assert len(result.negative_drivers) > len(result.positive_drivers)

    @pytest.mark.asyncio
    async def test_overall_assessment_mixed(self, db_session):
        comp = await _seed_company(db_session)

        # Two positive events
        for i in range(2):
            event = await _seed_event(
                db_session, title=f"Positive {i}", event_hash=f"mixpos{i}"
            )
            await _link_event_to_company(db_session, event.id, comp.id)
            await _seed_reasoning(
                db_session,
                event.id,
                payload={
                    "positive_companies": ["Reliance Industries"],
                    "negative_companies": [],
                    "confidence": 75,
                    "opportunities": [{"description": f"Opp {i}", "impact": "Medium"}],
                    "risks": [],
                    "biggest_takeaway": f"Positive {i}",
                },
            )

        # Two negative events
        for i in range(2):
            event = await _seed_event(
                db_session, title=f"Negative {i}", event_hash=f"mixneg{i}"
            )
            await _link_event_to_company(db_session, event.id, comp.id)
            await _seed_reasoning(
                db_session,
                event.id,
                payload={
                    "positive_companies": [],
                    "negative_companies": ["Reliance Industries"],
                    "confidence": 65,
                    "opportunities": [],
                    "risks": [{"description": f"Risk {i}", "impact": "Medium"}],
                    "biggest_takeaway": f"Negative {i}",
                },
            )

        await db_session.commit()

        svc = CompanyIntelligenceService(db_session)
        result = await svc.get_company_intelligence("Reliance Industries", days_back=0)

        assert result is not None
        assert result.overall_assessment == "Mixed"

    @pytest.mark.asyncio
    async def test_lookup_by_alias(self, db_session):
        """Service should find companies via alias."""
        await _seed_company(
            db_session,
            name="Reliance Industries",
            aliases=["RIL", "Reliance"],
        )
        await db_session.commit()

        svc = CompanyIntelligenceService(db_session)
        result = await svc.get_company_intelligence("RIL")
        assert result is not None
        assert result.company.name == "Reliance Industries"

    @pytest.mark.asyncio
    async def test_lookup_by_ticker(self, db_session):
        """Service should find companies via ticker."""
        await _seed_company(db_session, ticker="RELIANCE")
        await db_session.commit()

        svc = CompanyIntelligenceService(db_session)
        result = await svc.get_company_intelligence("RELIANCE")
        assert result is not None

    @pytest.mark.asyncio
    async def test_impact_direction_via_alias(self, db_session):
        """Impact direction should resolve even when reasoning uses an alias."""
        comp = await _seed_company(
            db_session,
            name="Reliance Industries",
            ticker="RELIANCE",
            aliases=["RIL"],
        )
        event = await _seed_event(db_session, event_hash="alias_impact1")
        await _link_event_to_company(db_session, event.id, comp.id)
        await _seed_reasoning(
            db_session,
            event.id,
            payload={
                "positive_companies": ["RIL"],
                "negative_companies": [],
                "confidence": 90,
                "opportunities": [],
                "risks": [],
            },
        )
        await db_session.commit()

        svc = CompanyIntelligenceService(db_session)
        result = await svc.get_company_intelligence("Reliance Industries", days_back=0)
        assert result is not None
        assert result.active_events[0].impact_direction == "positive"


# ======================================================================
# Unit Tests for Static Methods
# ======================================================================


class TestServiceHelpers:
    def test_extract_payload_none(self):
        result = CompanyIntelligenceService._extract_payload(None)
        assert result == {}

    def test_extract_payload_empty(self):
        r = ReasoningOutput(event_id=1, payload=None)
        result = CompanyIntelligenceService._extract_payload(r)
        assert result == {}

    def test_extract_payload_valid(self):
        r = ReasoningOutput(event_id=1, payload={"confidence": 85})
        result = CompanyIntelligenceService._extract_payload(r)
        assert result == {"confidence": 85}

    def test_determine_impact_positive(self):
        payload = {"positive_companies": ["Apple Inc."], "negative_companies": []}
        result = CompanyIntelligenceService._determine_impact_direction(
            payload, "apple inc.", [], "aapl"
        )
        assert result == "positive"

    def test_determine_impact_negative(self):
        payload = {"positive_companies": [], "negative_companies": ["Apple Inc."]}
        result = CompanyIntelligenceService._determine_impact_direction(
            payload, "apple inc.", [], "aapl"
        )
        assert result == "negative"

    def test_determine_impact_neutral(self):
        payload = {
            "positive_companies": ["Other Co"],
            "negative_companies": ["Another Co"],
        }
        result = CompanyIntelligenceService._determine_impact_direction(
            payload, "apple inc.", [], "aapl"
        )
        assert result == "neutral"

    def test_determine_impact_empty_payload(self):
        result = CompanyIntelligenceService._determine_impact_direction(
            {}, "apple inc.", [], "aapl"
        )
        assert result == "neutral"

    def test_compute_assessment_bullish(self):
        from app.schemas.company_intelligence import DriverItem

        pos = [
            DriverItem(description=f"d{i}", impact="High", source_event_id=i)
            for i in range(8)
        ]
        neg = [DriverItem(description="bad", impact="Low", source_event_id=99)]
        assert CompanyIntelligenceService._compute_assessment(pos, neg) == "Bullish"

    def test_compute_assessment_bearish(self):
        from app.schemas.company_intelligence import DriverItem

        pos = [DriverItem(description="good", impact="Low", source_event_id=1)]
        neg = [
            DriverItem(description=f"d{i}", impact="High", source_event_id=i)
            for i in range(8)
        ]
        assert CompanyIntelligenceService._compute_assessment(pos, neg) == "Bearish"

    def test_compute_assessment_mixed(self):
        from app.schemas.company_intelligence import DriverItem

        pos = [DriverItem(description="good", impact="Medium", source_event_id=1)]
        neg = [DriverItem(description="bad", impact="Medium", source_event_id=2)]
        assert CompanyIntelligenceService._compute_assessment(pos, neg) == "Mixed"

    def test_compute_assessment_neutral(self):
        assert CompanyIntelligenceService._compute_assessment([], []) == "Neutral"
