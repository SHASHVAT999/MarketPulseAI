from datetime import datetime

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.validation import EventReturn
from app.services.validation.market_data_service import MarketDataService

logger = structlog.get_logger(__name__)


class BacktestService:
    """Generates backtested market returns for historical events."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.market_data = MarketDataService()

    async def process_historical_event(
        self, event_id: int, event_date: datetime, company_id: int
    ) -> EventReturn:
        """Calculate the returns for a single company based on a historical event."""
        # 1. Fetch prices
        prices = await self.market_data.fetch_company_prices(company_id, event_date)
        benchmark_prices = await self.market_data.fetch_index_prices("SPY", event_date)

        # 2. Extract t0, t1, t3, t5, t10
        t0 = prices.get(0, 100.0)
        t1 = prices.get(1, t0)
        t3 = prices.get(3, t0)
        t5 = prices.get(5, t0)
        t10 = prices.get(10, t0)

        # Calculate percent returns
        r1 = ((t1 - t0) / t0) * 100.0 if t0 else 0.0
        r3 = ((t3 - t0) / t0) * 100.0 if t0 else 0.0
        r5 = ((t5 - t0) / t0) * 100.0 if t0 else 0.0
        r10 = ((t10 - t0) / t0) * 100.0 if t0 else 0.0

        b0 = benchmark_prices.get(0, 100.0)
        b3 = benchmark_prices.get(3, b0)
        bench_ret = ((b3 - b0) / b0) * 100.0 if b0 else 0.0

        # For our event study, let's use the 3-day abnormal return
        abnormal = r3 - bench_ret

        ev_return = EventReturn(
            event_id=event_id,
            company_id=company_id,
            t0_price=t0,
            t1_price=t1,
            t3_price=t3,
            t5_price=t5,
            t10_price=t10,
            return_1d=r1,
            return_3d=r3,
            return_5d=r5,
            return_10d=r10,
            benchmark_return=bench_ret,
            abnormal_return=abnormal,
        )
        self.session.add(ev_return)
        return ev_return
