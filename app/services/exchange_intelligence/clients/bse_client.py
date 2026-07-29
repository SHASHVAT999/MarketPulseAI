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
    parse_bse_announcement,
)
from app.services.exchange_intelligence.clients.base import (
    ExchangeClient,
    ExchangeClientError,
)
from app.services.exchange_intelligence.schemas import ExchangeAnnouncement

logger = structlog.get_logger(__name__)


class BSEClient(ExchangeClient):
    """Client for fetching announcements from Bombay Stock Exchange (BSE)."""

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
        # Typical BSE API endpoint for corporate announcements
        self.api_url = "https://api.bseindia.com/BseIndiaAPI/api/AnngetData/w"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
        reraise=True,
    )
    async def fetch_latest_announcements(self) -> List[ExchangeAnnouncement]:
        """Fetch and parse latest BSE corporate announcements."""
        try:
            async with httpx.AsyncClient(
                headers=self.headers, timeout=self.timeout
            ) as client:
                # BSE API usually expects some query params, e.g. pagination or segment
                # We will fetch a sensible default for equity announcements.
                params = {
                    "strCat": "-1",
                    "strPrevDate": "20260714",
                    "strScrip": "",
                    "strSearch": "P",
                    "strToDate": "20260714",
                    "strType": "C",
                    "pageno": "1",
                }

                response = await client.get(self.api_url, params=params)

                if response.status_code in (403, 404):
                    raise ExchangeClientError(
                        f"Fatal HTTP error {response.status_code}"
                        " while fetching BSE API"
                    )

                response.raise_for_status()
                data = response.json()

                raw_announcements = (
                    data.get("Table", []) if isinstance(data, dict) else data
                )
                if not isinstance(raw_announcements, list):
                    raw_announcements = []

                parsed_announcements = []
                for raw in raw_announcements:
                    try:
                        parsed = parse_bse_announcement(raw)
                        parsed_announcements.append(parsed)
                    except Exception as e:
                        logger.warning(
                            "bse_client_parse_error", error=str(e), payload=raw
                        )

                return parsed_announcements

        except ExchangeClientError:
            raise
        except httpx.RequestError as e:
            raise ExchangeClientError(f"Network error while fetching BSE API: {e}")
        except httpx.HTTPStatusError as e:
            raise ExchangeClientError(
                f"HTTP error {e.response.status_code} while fetching BSE API"
            )
        except Exception as e:
            raise ExchangeClientError(f"Unexpected error in BSEClient: {e}")
