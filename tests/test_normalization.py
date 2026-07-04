"""Tests for RSS entry normalization."""

from app.rss.rss_fetcher import normalize_entry
from app.rss.rss_sources import RSSSource


def _make_source(**overrides: object) -> RSSSource:
    """Helper to build a test RSSSource."""
    defaults = {
        "name": "TestSource",
        "url": "https://example.com/feed.xml",
        "country": "India",
        "category": "Government",
        "poll_interval_seconds": 300,
        "enabled": True,
    }
    defaults.update(overrides)
    return RSSSource(**defaults)  # type: ignore[arg-type]


class TestNormalizeEntry:
    """Verify RSS entry normalization to EventCreate schema."""

    def test_basic_normalization(self) -> None:
        """Standard RSS entry is normalized correctly."""
        entry: dict[str, object] = {
            "title": "RBI announces new policy",
            "summary": "A summary of the policy.",
            "link": "https://rbi.org.in/news/1234",
            "published": "Mon, 15 Jan 2024 12:00:00 +0000",
        }
        source = _make_source(name="RBI", country="India", category="Central Bank")
        result = normalize_entry(entry, source)

        assert result.title == "RBI announces new policy"
        assert result.summary == "A summary of the policy."
        assert result.link == "https://rbi.org.in/news/1234"
        assert result.source == "RBI"
        assert result.country == "India"
        assert result.category == "Central Bank"
        assert result.event_type == "rss"
        assert result.published_at is not None
        assert result.event_hash is not None
        assert len(result.event_hash) == 64

    def test_missing_title_defaults_to_untitled(self) -> None:
        """Missing title defaults to 'Untitled'."""
        entry: dict[str, object] = {"summary": "No title here."}
        source = _make_source()
        result = normalize_entry(entry, source)
        assert result.title == "Untitled"

    def test_missing_published_date(self) -> None:
        """Missing published date results in None."""
        entry: dict[str, object] = {"title": "No date"}
        source = _make_source()
        result = normalize_entry(entry, source)
        assert result.published_at is None

    def test_content_extraction(self) -> None:
        """Content is extracted from the content list."""
        entry: dict[str, object] = {
            "title": "Content test",
            "content": [{"value": "<p>Full content</p>", "type": "text/html"}],
        }
        source = _make_source()
        result = normalize_entry(entry, source)
        assert result.content == "<p>Full content</p>"

    def test_raw_payload_stored(self) -> None:
        """The raw entry is stored as JSON string."""
        entry: dict[str, object] = {"title": "Payload test", "link": "http://x.com"}
        source = _make_source()
        result = normalize_entry(entry, source)
        assert result.raw_payload is not None
        assert "Payload test" in result.raw_payload

    def test_country_and_category_from_source(self) -> None:
        """Country and category come from the source config, not the entry."""
        entry: dict[str, object] = {"title": "Test"}
        source = _make_source(country="United States", category="Treasury")
        result = normalize_entry(entry, source)
        assert result.country == "United States"
        assert result.category == "Treasury"
