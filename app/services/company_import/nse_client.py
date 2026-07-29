import csv
import re
from dataclasses import dataclass
from io import StringIO
from typing import List

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

NSE_EQUITY_LIST_URL = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"


@dataclass
class NSECompany:
    symbol: str
    name: str
    isin: str | None


class NSEClientError(Exception):
    """Raised when NSE client fails to fetch or parse data."""


class NSEClient:
    """Client for interacting with National Stock Exchange public data."""

    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
        reraise=True,
    )
    async def fetch_listed_companies(self) -> List[NSECompany]:
        """Download and parse the list of NSE equities."""
        try:
            async with httpx.AsyncClient(
                headers=self.headers, timeout=self.timeout
            ) as client:
                response = await client.get(NSE_EQUITY_LIST_URL)

                # Fail fast on 403 or 404
                if response.status_code in (403, 404):
                    raise NSEClientError(
                        f"Fatal HTTP error {response.status_code}"
                        " while fetching NSE data"
                    )

                response.raise_for_status()

                content = response.text
                return self._parse_csv(content)
        except NSEClientError:
            raise
        except httpx.RequestError as e:
            raise NSEClientError(f"Network error while fetching NSE data: {e}")
        except httpx.HTTPStatusError as e:
            raise NSEClientError(
                f"HTTP error {e.response.status_code} while fetching NSE data"
            )
        except Exception as e:
            raise NSEClientError(f"Unexpected error: {e}")

    def _parse_csv(self, content: str) -> List[NSECompany]:
        """Parse the NSE CSV format.

        Note: The NSE CSV often contains leading spaces in column headers.
        """
        companies = []
        reader = csv.DictReader(StringIO(content))

        # Clean headers (strip leading/trailing whitespace)
        if reader.fieldnames:
            reader.fieldnames = [str(f).strip() for f in reader.fieldnames]

        # ISIN validation pattern: 12 alphanumeric characters
        isin_pattern = re.compile(r"^[A-Z0-9]{12}$", re.IGNORECASE)

        for row in reader:
            symbol = row.get("SYMBOL", "").strip()
            name = row.get("NAME OF COMPANY", "").strip()
            raw_isin = row.get("ISIN NUMBER", "").strip()

            isin = raw_isin if isin_pattern.match(raw_isin) else None

            if symbol and name:
                companies.append(NSECompany(symbol=symbol, name=name, isin=isin))

        if not companies:
            raise NSEClientError("Successfully fetched CSV but found no companies.")

        return companies
