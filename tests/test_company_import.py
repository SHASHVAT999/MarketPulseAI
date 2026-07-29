from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.company_repository import CompanyRepository
from app.services.company_import.alias_generator import generate_aliases
from app.services.company_import.company_import_service import CompanyImportService
from app.services.company_import.nse_client import NSECompany


def test_alias_generator():
    """Test standard alias generation."""
    aliases = generate_aliases("Reliance Industries Limited", "RELIANCE")

    assert "Reliance Industries Limited" in aliases
    assert "Reliance Industries" in aliases
    assert "Reliance" in aliases
    assert "RELIANCE" in aliases

    aliases_hdfc = generate_aliases("HDFC Bank Limited", "HDFCBANK")
    assert "HDFC Bank Limited" in aliases_hdfc
    assert "HDFC Bank" in aliases_hdfc
    assert "HDFC" in aliases_hdfc
    assert "HDFCBANK" in aliases_hdfc

    # Edge cases (noise filtering)
    aliases_edge = generate_aliases("The India Company Ltd.", "INDCO")
    assert "The" not in aliases_edge
    assert "India" not in aliases_edge
    assert "Company" not in aliases_edge
    # "INDCO" should be present, "India Company Ltd." might reduce
    # to nothing due to STOP_WORDS,
    # but the original is included, plus "INDCO".
    assert "INDCO" in aliases_edge

    aliases_short = generate_aliases("A B C", "ABC")
    assert "A" not in aliases_short
    assert "B" not in aliases_short
    assert "C" not in aliases_short
    assert "ABC" in aliases_short


@pytest.mark.asyncio
async def test_company_upsert(db_session: AsyncSession):
    """Test the upsert mechanism in the repository."""
    repo = CompanyRepository(db_session)

    # 1. Insert new
    company1, is_new1 = await repo.upsert_company(
        ticker="TEST1",
        name="Test Company",
        isin="INE001",
        exchange="NSE",
        aliases=["Test"],
    )
    assert is_new1 is True
    assert company1.ticker == "TEST1"
    assert company1.isin == "INE001"
    await db_session.flush()

    # 2. Update existing
    company2, is_new2 = await repo.upsert_company(
        ticker="TEST1",
        name="Test Company Updated",
        isin="INE002",
        exchange="NSE",
        aliases=["Test", "Updated"],
    )
    assert is_new2 is False
    assert company2.id == company1.id
    assert company2.name == "Test Company Updated"
    assert company2.isin == "INE002"
    assert company2.aliases is not None and "Updated" in company2.aliases

    # 3. Update existing but with missing ISIN - should preserve existing
    company3, is_new3 = await repo.upsert_company(
        ticker="TEST1",
        name="Test Company Again",
        isin=None,
        exchange="NSE",
        aliases=["Test", "Updated", "Again"],
    )
    assert is_new3 is False
    assert company3.isin == "INE002"  # Preserved!


@pytest.mark.asyncio
async def test_company_import_service(db_session: AsyncSession, monkeypatch):
    """Test the full import service flow with mocked NSE Client."""
    service = CompanyImportService(db_session)

    # Mock the NSE Client to return 2 unique companies and 1 duplicate
    mock_client = AsyncMock()
    mock_client.fetch_listed_companies.return_value = [
        NSECompany(
            symbol="RELIANCE", name="Reliance Industries Limited", isin="INE002A01018"
        ),
        NSECompany(
            symbol="TCS", name="Tata Consultancy Services Limited", isin="INE467B01029"
        ),
        NSECompany(
            symbol="TCS", name="Tata Consultancy Services", isin="INE467B01029"
        ),  # Duplicate ticker
    ]
    service._client = mock_client

    # First run (inserts)
    metrics1 = await service.import_nse_companies()
    assert metrics1["downloaded"] == 3
    assert metrics1["inserted"] == 2
    assert metrics1["updated"] == 0
    assert metrics1["skipped"] == 1
    assert metrics1["failed"] == 0

    # Second run (updates/no-ops)
    metrics2 = await service.import_nse_companies()
    assert metrics2["downloaded"] == 3
    assert metrics2["inserted"] == 0
    assert metrics2["updated"] == 2
    assert metrics2["skipped"] == 1
    assert metrics2["failed"] == 0


@pytest.mark.asyncio
async def test_company_import_service_failure_resilience(
    db_session: AsyncSession, monkeypatch
):
    """Test that a failure in one company does not crash the whole import."""
    service = CompanyImportService(db_session)

    # Mock the NSE Client to return 2 companies
    mock_client = AsyncMock()
    mock_client.fetch_listed_companies.return_value = [
        NSECompany(symbol="FAIL", name="Fail Company", isin="INEFAIL"),
        NSECompany(symbol="SUCCESS", name="Success Company", isin="INESUCCESS"),
    ]
    service._client = mock_client

    # Mock upsert to fail on 'FAIL'
    original_upsert = service._repository.upsert_company

    async def mock_upsert(ticker, **kwargs):
        if ticker == "FAIL":
            raise ValueError("Database constraint error")
        return await original_upsert(ticker=ticker, **kwargs)

    monkeypatch.setattr(service._repository, "upsert_company", mock_upsert)

    metrics = await service.import_nse_companies()

    assert metrics["downloaded"] == 2
    assert metrics["inserted"] == 1
    assert metrics["failed"] == 1
    assert metrics["updated"] == 0
