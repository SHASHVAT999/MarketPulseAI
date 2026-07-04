from datetime import datetime, timezone

import pytest

from app.models.graph import Direction, Relationship, RelationshipType
from app.models.validation import EventReturn, HistoricalEvent
from app.services.validation.backtest_service import BacktestService
from app.services.validation.confidence_service import ConfidenceService
from app.services.validation.event_study_service import EventStudyService
from app.services.validation.market_data_service import MarketDataService
from app.services.validation.statistics_service import StatisticsService
from app.services.validation.validation_service import ValidationService


def test_statistics_service():
    data = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert StatisticsService.average(data) == 3.0
    assert StatisticsService.median(data) == 3.0
    assert StatisticsService.variance(data, sample=False) == 2.0
    assert StatisticsService.std_dev(data, sample=False) == pytest.approx(1.414, 0.01)

    # single element
    assert StatisticsService.average([]) == 0.0
    assert StatisticsService.average([5.0]) == 5.0
    assert StatisticsService.variance([5.0], sample=True) == 0.0


def test_confidence_service():
    score = ConfidenceService.calculate_historical_support(50, 0.05, 0.001, 0.8)
    assert score > 0.5

    low_score = ConfidenceService.calculate_historical_support(2, 0.01, 0.5, 0.5)
    assert low_score == 0.1

    combined = ConfidenceService.combine_scores(0.8, 0.7)
    assert combined == pytest.approx(0.74, 0.01)


@pytest.mark.asyncio
async def test_market_data_service():
    svc = MarketDataService()
    dt = datetime(2023, 1, 1, tzinfo=timezone.utc)

    company_prices = await svc.fetch_company_prices(1, dt)
    assert len(company_prices) == 32  # -1 to 30 = 32 days
    assert -1 in company_prices

    idx_prices = await svc.fetch_index_prices("SPY", dt)
    assert len(idx_prices) == 32

    sec_prices = await svc.fetch_sector_prices(1, dt)
    assert len(sec_prices) == 32

    norm = svc.normalize_prices(company_prices, base_day=-1)
    assert norm[-1] == 100.0


@pytest.mark.asyncio
async def test_event_study_service(db_session):
    svc = EventStudyService(db_session)

    # Empty
    empty = await svc.run_event_study(1, [])
    assert empty.sample_size == 0

    returns = [
        EventReturn(abnormal_return=0.05),
        EventReturn(abnormal_return=0.03),
        EventReturn(abnormal_return=-0.01),
        EventReturn(abnormal_return=0.02),
        EventReturn(abnormal_return=0.04),
    ]
    study = await svc.run_event_study(1, returns)
    assert study.sample_size == 5
    assert study.positive_ratio == 0.8
    assert study.average_return > 0


@pytest.mark.asyncio
async def test_backtest_service(db_session):
    svc = BacktestService(db_session)
    dt = datetime(2023, 1, 1, tzinfo=timezone.utc)

    ev_ret = await svc.process_historical_event(1, dt, 1)
    assert ev_ret.event_id == 1
    assert ev_ret.company_id == 1
    assert ev_ret.t0_price is not None


@pytest.mark.asyncio
async def test_validation_service(db_session):
    # Setup relationship
    rel = Relationship(
        source_type="topic",
        source_id=1,
        target_type="sector",
        target_id=1,
        relationship_type=RelationshipType.AFFECTS,
        direction=Direction.POSITIVE,
    )
    db_session.add(rel)
    await db_session.flush()

    # Setup historical event
    dt = datetime(2023, 1, 1, tzinfo=timezone.utc)
    hist_ev = HistoricalEvent(event_id=10, event_date=dt, relationship_id=rel.id)
    db_session.add(hist_ev)
    await db_session.flush()

    # Setup return
    ev_ret = EventReturn(event_id=10, company_id=1, abnormal_return=0.05)
    db_session.add(ev_ret)
    await db_session.flush()

    svc = ValidationService(db_session)

    # Test unfound
    assert await svc.validate_relationship(999) is None

    study = await svc.validate_relationship(rel.id)

    assert study is not None
    assert study.sample_size == 1

    await db_session.refresh(rel)
    assert rel.historical_support is not None
    assert rel.combined_score is not None
