import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.intelligence import Company, EventCompany
from app.repositories.company_repository import CompanyRepository
from app.services.ai.schemas.reasoning_schema import ReasoningOutputSchema
from app.services.company_linking.company_linking_service import CompanyLinkingService
from app.services.company_linking.company_resolver import CompanyResolverService


@pytest.fixture
def mock_reasoning_schema():
    # Helper to generate a dummy valid reasoning output
    return ReasoningOutputSchema(
        market_outlook="Bullish",
        time_horizon="Intraday",
        confidence=90,
        priority="High",
        biggest_takeaway="Test takeaway",
        things_to_watch=["Test"],
        affected_sectors=["Test Sector"],
        positive_companies=["Reliance Industries Limited", "Unknown Startup", "TCS"],
        negative_companies=["HDFC Bank Ltd."],
        neutral_companies=["TATAMOTORS"],
        summary="Test",
        market_interpretation="Test",
        confidence_adjustment=0.0,
        second_order_effects=[],
        historical_analogues=[],
        risks=[],
        opportunities=[],
        uncertainties=[],
        bull_case={"description": "Test", "probability": 0.5},
        bear_case={"description": "Test", "probability": 0.3},
        base_case={"description": "Test", "probability": 0.2},
        reasoning="Test reasoning",
        timestamp="2026-07-15T00:00:00Z",
    )


@pytest.mark.asyncio
async def test_company_resolver(db_session: AsyncSession):
    repo = CompanyRepository(db_session)
    resolver = CompanyResolverService(repo)

    # Insert some dummy companies
    c1 = Company(
        ticker="RELIANCE",
        name="Reliance Industries Limited",
        aliases=["Reliance", "RIL"],
    )
    c2 = Company(ticker="HDFCBANK", name="HDFC Bank Limited", aliases=["HDFC Bank"])
    c3 = Company(
        ticker="TCS", name="Tata Consultancy Services", aliases=["Tata Consultancy"]
    )
    c4 = Company(ticker="TATAMOTORS", name="Tata Motors Ltd", aliases=[])

    db_session.add_all([c1, c2, c3, c4])
    await db_session.flush()

    # 1. Exact ticker
    resolved = await resolver.resolve_company("RELIANCE")
    assert resolved is not None
    assert resolved.company.id == c1.id
    assert resolved.match_type == "exact_ticker"
    assert resolved.confidence == 100.0

    # 2. Exact name
    resolved = await resolver.resolve_company("HDFC Bank Limited")
    assert resolved is not None
    assert resolved.company.id == c2.id
    assert resolved.match_type == "exact_name"

    # 3. Exact alias
    resolved = await resolver.resolve_company("RIL")
    assert resolved is not None
    assert resolved.company.id == c1.id
    assert resolved.match_type == "exact_alias"

    # 4. Normalized match (ignores case, punctuation, and suffixes if defined)
    resolved = await resolver.resolve_company("Reliance Industries Ltd.")
    assert resolved is not None
    assert resolved.company.id == c1.id
    assert "normalized" in resolved.match_type

    # 5. Fuzzy match
    resolved = await resolver.resolve_company("Tata Consultncy Servces")
    assert resolved is not None
    assert resolved.company.id == c3.id
    assert resolved.match_type == "fuzzy"

    # 6. Unknown
    resolved = await resolver.resolve_company("Some Random Unknown Startup")
    assert resolved is None

    # 7. < 5 length fuzzy bypass (should fail fuzzy, skip)
    resolved = await resolver.resolve_company("ABCD")
    assert resolved is None

    # 8. All uppercase fuzzy bypass (treated as abbreviation/ticker, fails fuzzy)
    resolved = await resolver.resolve_company("TATAMOTR")
    assert resolved is None


@pytest.mark.asyncio
async def test_company_linking_service(
    db_session: AsyncSession, mock_reasoning_schema: ReasoningOutputSchema
):
    linker = CompanyLinkingService(db_session)

    c1 = Company(ticker="RELIANCE", name="Reliance Industries Limited", aliases=[])
    c2 = Company(ticker="HDFCBANK", name="HDFC Bank Limited", aliases=[])
    c3 = Company(ticker="TCS", name="Tata Consultancy Services", aliases=[])
    c4 = Company(ticker="TATAMOTORS", name="Tata Motors Ltd", aliases=[])

    db_session.add_all([c1, c2, c3, c4])
    await db_session.flush()

    # Link for event ID 1
    metrics = await linker.link_companies(1, mock_reasoning_schema)
    await db_session.flush()

    assert metrics["detected"] == 5  # Reliance, Unknown, TCS, HDFC, TataMotors
    assert metrics["resolved"] == 4
    assert metrics["skipped_unresolved"] == 1
    assert metrics["skipped_duplicate"] == 0
    assert metrics["failed"] == 0

    # Verify DB state
    links_res = await db_session.execute(
        select(EventCompany).where(EventCompany.event_id == 1)
    )
    links = links_res.scalars().all()
    assert len(links) == 4

    # Run again - Idempotency
    metrics2 = await linker.link_companies(1, mock_reasoning_schema)
    assert metrics2["detected"] == 5
    assert metrics2["resolved"] == 0
    assert metrics2["skipped_duplicate"] == 4
    assert metrics2["skipped_unresolved"] == 1
