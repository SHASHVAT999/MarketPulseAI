from datetime import datetime, timedelta
from typing import Dict, Tuple

from app.services.ai.schemas.reasoning_schema import ReasoningOutputSchema


class ResponseCache:
    """In-memory cache for AI responses with TTL."""

    _cache: Dict[str, Tuple[ReasoningOutputSchema, datetime]] = {}

    @classmethod
    def get(cls, key: str) -> ReasoningOutputSchema | None:
        """Retrieve a cached response if it exists and has not expired."""
        if key in cls._cache:
            item, expires_at = cls._cache[key]
            if datetime.now() < expires_at:
                return item
            else:
                del cls._cache[key]
        return None

    @classmethod
    def set(
        cls, key: str, output: ReasoningOutputSchema, ttl_seconds: int = 3600
    ) -> None:
        """Store a response in the cache with a TTL."""
        expires_at = datetime.now() + timedelta(seconds=ttl_seconds)
        cls._cache[key] = (output, expires_at)

    @classmethod
    def clear(cls) -> None:
        """Clear the entire cache."""
        cls._cache.clear()
