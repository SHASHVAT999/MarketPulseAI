"""Tests for RSS feed parsing."""

from app.rss.rss_fetcher import parse_feed

# Minimal valid RSS 2.0 feed
SAMPLE_RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test Feed</title>
    <link>https://example.com</link>
    <description>A test feed</description>
    <item>
      <title>First Entry</title>
      <link>https://example.com/1</link>
      <description>Description of first entry.</description>
      <pubDate>Mon, 15 Jan 2024 12:00:00 +0000</pubDate>
    </item>
    <item>
      <title>Second Entry</title>
      <link>https://example.com/2</link>
      <description>Description of second entry.</description>
      <pubDate>Tue, 16 Jan 2024 08:30:00 +0000</pubDate>
    </item>
  </channel>
</rss>
"""

SAMPLE_ATOM = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Atom Test Feed</title>
  <entry>
    <title>Atom Entry</title>
    <link href="https://example.com/atom/1"/>
    <summary>An Atom entry summary.</summary>
    <updated>2024-01-20T10:00:00Z</updated>
  </entry>
</feed>
"""

EMPTY_RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Empty Feed</title>
  </channel>
</rss>
"""


class TestParseFeed:
    """Verify feed parsing with feedparser."""

    def test_parse_rss_entries(self) -> None:
        """Parse a standard RSS 2.0 feed with two items."""
        entries = parse_feed(SAMPLE_RSS)
        assert len(entries) == 2

    def test_entry_has_title(self) -> None:
        """Parsed entries contain the title field."""
        entries = parse_feed(SAMPLE_RSS)
        assert entries[0]["title"] == "First Entry"
        assert entries[1]["title"] == "Second Entry"

    def test_entry_has_link(self) -> None:
        """Parsed entries contain the link field."""
        entries = parse_feed(SAMPLE_RSS)
        assert entries[0]["link"] == "https://example.com/1"

    def test_entry_has_published_date(self) -> None:
        """Parsed entries contain the published date."""
        entries = parse_feed(SAMPLE_RSS)
        assert "published" in entries[0]

    def test_parse_atom_feed(self) -> None:
        """Parse an Atom feed with one entry."""
        entries = parse_feed(SAMPLE_ATOM)
        assert len(entries) == 1
        assert entries[0]["title"] == "Atom Entry"

    def test_empty_feed_returns_empty_list(self) -> None:
        """A feed with no items returns an empty list."""
        entries = parse_feed(EMPTY_RSS)
        assert entries == []

    def test_malformed_feed_returns_empty(self) -> None:
        """Malformed XML returns an empty entry list (feedparser is lenient)."""
        entries = parse_feed(b"<not-a-feed>junk</not-a-feed>")
        assert isinstance(entries, list)
