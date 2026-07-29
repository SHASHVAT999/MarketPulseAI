"""Pydantic schemas for the Unified Search domain layer.

Lightweight result model — no frontend-specific fields.
"""

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    """A single search result across any entity type."""

    type: str = Field(description="Result type: company, event, sector, topic")
    id: int = Field(description="Primary key of the matched record")
    title: str = Field(description="Primary display text")
    subtitle: str = Field(
        default="", description="Secondary text (ticker, source, etc.)"
    )
    relevance: float = Field(
        ge=0.0,
        le=1.0,
        description="Relevance score: 1.0 = exact, 0.0 = weakest",
    )


class SearchResponse(BaseModel):
    """Aggregated search results across all entity types."""

    query: str
    results: list[SearchResult] = Field(default_factory=list)
    total: int = Field(default=0, description="Total results returned")
