"""RSS source configuration with strongly typed source objects."""

from pydantic import BaseModel


class RSSSource(BaseModel):
    """Strongly typed configuration for a single RSS feed source."""

    name: str
    url: str
    country: str
    category: str
    poll_interval_seconds: int = 300
    enabled: bool = True


# ---------------------------------------------------------------------------
# India sources
# ---------------------------------------------------------------------------
_INDIA_SOURCES: list[RSSSource] = [
    RSSSource(
        name="PIB",
        url="https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3",
        country="India",
        category="Government",
        poll_interval_seconds=300,
    ),
    RSSSource(
        name="RBI",
        url="https://www.rbi.org.in/pressreleases_rss.xml",
        country="India",
        category="Central Bank",
        poll_interval_seconds=300,
    ),
    RSSSource(
        name="SEBI",
        url="https://www.sebi.gov.in/sebirss.xml",
        country="India",
        category="Securities Regulator",
        poll_interval_seconds=300,
    ),
    RSSSource(
        name="Ministry of Finance",
        url="https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=46",
        country="India",
        category="Government Finance",
        poll_interval_seconds=300,
    ),
    RSSSource(
        name="NSE Announcements",
        url="https://www.nseindia.com/api/corporate-announcements?index=equities",
        country="India",
        category="Stock Exchange",
        poll_interval_seconds=600,
        enabled=False,  # Requires special handling (JSON API, not RSS)
    ),
]

# ---------------------------------------------------------------------------
# United States sources
# ---------------------------------------------------------------------------
_US_SOURCES: list[RSSSource] = [
    RSSSource(
        name="Federal Reserve",
        url="https://www.federalreserve.gov/feeds/press_all.xml",
        country="United States",
        category="Central Bank",
        poll_interval_seconds=300,
    ),
    RSSSource(
        name="Treasury",
        url="https://home.treasury.gov/system/files/136/treasury-rss.xml",
        country="United States",
        category="Government Finance",
        poll_interval_seconds=300,
    ),
    RSSSource(
        name="BLS",
        url="https://www.bls.gov/feed/bls_latest.rss",
        country="United States",
        category="Labor Statistics",
        poll_interval_seconds=600,
    ),
    RSSSource(
        name="BEA",
        url="https://www.bea.gov/rss.xml",
        country="United States",
        category="Economic Analysis",
        poll_interval_seconds=600,
    ),
    RSSSource(
        name="SEC",
        url="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=8-K&dateb=&owner=include&count=40&search_text=&action=getcompany&RSS=1",
        country="United States",
        category="Securities Regulator",
        poll_interval_seconds=300,
        enabled=False,  # Complex URL, may need adjustments
    ),
]

# ---------------------------------------------------------------------------
# Combined registry
# ---------------------------------------------------------------------------
RSS_SOURCES: list[RSSSource] = _INDIA_SOURCES + _US_SOURCES


def get_enabled_sources() -> list[RSSSource]:
    """Return only the sources that are currently enabled.

    Returns:
        Filtered list of enabled RSS sources.
    """
    return [s for s in RSS_SOURCES if s.enabled]


def get_sources_by_country(country: str) -> list[RSSSource]:
    """Return sources for a specific country.

    Args:
        country: Country name to filter by.

    Returns:
        List of sources matching the country.
    """
    return [s for s in RSS_SOURCES if s.country == country]
