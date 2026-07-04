"""Tests for event hash generation."""

from datetime import datetime, timezone

from app.rss.rss_fetcher import generate_hash


class TestGenerateHash:
    """Verify SHA-256 hash generation for deduplication."""

    def test_deterministic(self) -> None:
        """Same inputs always produce the same hash."""
        dt = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
        h1 = generate_hash("Test Title", dt, "RBI")
        h2 = generate_hash("Test Title", dt, "RBI")
        assert h1 == h2

    def test_hash_is_64_char_hex(self) -> None:
        """SHA-256 produces a 64-character hexadecimal string."""
        h = generate_hash("Title", None, "Source")
        assert len(h) == 64
        assert all(c in "0123456789abcdef" for c in h)

    def test_different_titles_produce_different_hashes(self) -> None:
        """Changing the title changes the hash."""
        dt = datetime(2024, 6, 1, tzinfo=timezone.utc)
        h1 = generate_hash("Alpha", dt, "Source")
        h2 = generate_hash("Beta", dt, "Source")
        assert h1 != h2

    def test_different_sources_produce_different_hashes(self) -> None:
        """Changing the source changes the hash."""
        dt = datetime(2024, 6, 1, tzinfo=timezone.utc)
        h1 = generate_hash("Title", dt, "RBI")
        h2 = generate_hash("Title", dt, "SEBI")
        assert h1 != h2

    def test_different_dates_produce_different_hashes(self) -> None:
        """Changing the published_at changes the hash."""
        dt1 = datetime(2024, 1, 1, tzinfo=timezone.utc)
        dt2 = datetime(2024, 1, 2, tzinfo=timezone.utc)
        h1 = generate_hash("Title", dt1, "Source")
        h2 = generate_hash("Title", dt2, "Source")
        assert h1 != h2

    def test_none_date_handled(self) -> None:
        """None published_at still produces a valid hash."""
        h = generate_hash("Title", None, "Source")
        assert isinstance(h, str)
        assert len(h) == 64

    def test_empty_title(self) -> None:
        """Empty title still produces a valid hash."""
        h = generate_hash("", None, "Source")
        assert len(h) == 64
