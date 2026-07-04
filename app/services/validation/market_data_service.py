import random
from datetime import datetime

import structlog

logger = structlog.get_logger(__name__)


class MarketDataService:
    """Provides market data for event studies (currently uses synthetic data)."""

    async def fetch_company_prices(
        self,
        company_id: int,
        event_date: datetime,
        days_before: int = 1,
        days_after: int = 30,
    ) -> dict[int, float]:
        """Fetch daily prices for a company around an event date.
        Returns a dictionary mapping relative days (e.g., -1, 0, 1) to prices.
        """
        # Synthetic generation for testing
        random.seed(hash((company_id, event_date.timestamp())))
        base_price = 100.0 + (company_id % 100)
        prices = {}
        current_price = base_price

        for day_offset in range(-days_before, days_after + 1):
            change = random.uniform(-0.02, 0.022)
            current_price *= 1 + change
            prices[day_offset] = current_price

        return prices

    async def fetch_index_prices(
        self,
        index_name: str,
        event_date: datetime,
        days_before: int = 1,
        days_after: int = 30,
    ) -> dict[int, float]:
        """Fetch daily prices for a benchmark index."""
        random.seed(hash((index_name, event_date.timestamp())))
        base_price = 4000.0
        prices = {}
        current_price = base_price

        for day_offset in range(-days_before, days_after + 1):
            change = random.uniform(-0.01, 0.01)
            current_price *= 1 + change
            prices[day_offset] = current_price

        return prices

    async def fetch_sector_prices(
        self,
        sector_id: int,
        event_date: datetime,
        days_before: int = 1,
        days_after: int = 30,
    ) -> dict[int, float]:
        """Fetch daily prices for a sector index."""
        random.seed(hash((sector_id, event_date.timestamp())))
        base_price = 500.0
        prices = {}
        current_price = base_price

        for day_offset in range(-days_before, days_after + 1):
            change = random.uniform(-0.015, 0.015)
            current_price *= 1 + change
            prices[day_offset] = current_price

        return prices

    async def cache_prices(self) -> None:
        """Cache prices to avoid rate limits (stub)."""
        await logger.ainfo("market_prices_cached")

    def normalize_prices(
        self, prices: dict[int, float], base_day: int = -1
    ) -> dict[int, float]:
        """Normalize a price series so the base day equals 100."""
        if base_day not in prices:
            return prices

        base_val = prices[base_day]
        return {day: (price / base_val) * 100 for day, price in prices.items()}
