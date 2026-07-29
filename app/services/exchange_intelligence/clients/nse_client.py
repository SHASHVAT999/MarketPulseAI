from typing import List

import httpx
import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.services.exchange_intelligence.announcement_parser import (
    parse_nse_announcement,
)
from app.services.exchange_intelligence.clients.base import (
    ExchangeClient,
    ExchangeClientError,
)
from app.services.exchange_intelligence.schemas import ExchangeAnnouncement

logger = structlog.get_logger(__name__)


class NSEClient(ExchangeClient):
    """Client for fetching announcements from National Stock Exchange (NSE)."""

    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
                " AppleWebKit/537.36 (KHTML, like Gecko)"
                " Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Language": "en-US,en;q=0.9",
        }
        self.base_url = "https://www.nseindia.com"
        self.api_url = f"{self.base_url}/api/corporate-announcements?index=equities"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
        reraise=True,
    )
    async def fetch_latest_announcements(self) -> List[ExchangeAnnouncement]:
        """Fetch and parse latest NSE corporate announcements."""
        try:
            async with httpx.AsyncClient(
                headers=self.headers, timeout=self.timeout
            ) as client:
                # 1. Fetch homepage to get cookies (NSE WAF requirement)
                try:
                    await client.get(self.base_url)
                except Exception as e:
                    logger.warning("nse_client_homepage_fetch_failed", error=str(e))

                # 2. Fetch the API
                response = await client.get(self.api_url)

                if response.status_code in (403, 404):
                    raise ExchangeClientError(
                        f"Fatal HTTP error {response.status_code}"
                        " while fetching NSE API"
                    )

                response.raise_for_status()
                data = response.json()

                raw_announcements = (
                    data if isinstance(data, list) else data.get("data", [])
                )

                parsed_announcements = []
                for raw in raw_announcements:
                    try:
                        parsed = parse_nse_announcement(raw)
                        parsed_announcements.append(parsed)
                    except Exception as e:
                        logger.warning(
                            "nse_client_parse_error", error=str(e), payload=raw
                        )

                return parsed_announcements

        except ExchangeClientError:
            raise
        except httpx.RequestError as e:
            raise ExchangeClientError(f"Network error while fetching NSE API: {e}")
        except httpx.HTTPStatusError as e:
            raise ExchangeClientError(
                f"HTTP error {e.response.status_code} while fetching NSE API"
            )
        except Exception as e:
            raise ExchangeClientError(f"Unexpected error in NSEClient: {e}")
