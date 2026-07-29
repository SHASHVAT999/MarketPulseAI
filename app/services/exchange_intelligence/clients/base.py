from abc import ABC, abstractmethod
from typing import List

from app.services.exchange_intelligence.schemas import ExchangeAnnouncement


class ExchangeClientError(Exception):
    """Raised when an exchange client fails to fetch data."""


class ExchangeClient(ABC):
    """Abstract interface for all Exchange clients."""

    @abstractmethod
    async def fetch_latest_announcements(self) -> List[ExchangeAnnouncement]:
        """Fetch the latest corporate announcements from the exchange."""
        pass
