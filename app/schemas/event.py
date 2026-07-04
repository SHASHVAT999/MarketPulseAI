"""Pydantic v2 schemas for Event API request/response models."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

# ---------------------------------------------------------------------------
# Request / input schemas
# ---------------------------------------------------------------------------


class EventCreate(BaseModel):
    """Schema for creating a new event (internal use by ingestion)."""

    title: str
    summary: str | None = None
    content: str | None = None
    link: str | None = None
    source: str
    country: str | None = None
    category: str | None = None
    published_at: datetime | None = None
    event_type: str | None = None
    raw_payload: str | None = None
    event_hash: str


class EventFilters(BaseModel):
    """Query filters for listing events."""

    country: str | None = None
    source: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    sort_by: str = "published_at"
    sort_order: str = "desc"


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------


class EventResponse(BaseModel):
    """Schema for a single event in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    title: str
    summary: str | None = None
    content: str | None = None
    link: str | None = None
    source: str
    country: str | None = None
    category: str | None = None
    published_at: datetime | None = None
    fetched_at: datetime
    event_type: str | None = None
    event_hash: str
    created_at: datetime
    updated_at: datetime


class EventListResponse(BaseModel):
    """Paginated response for event listing."""

    total: int
    limit: int
    offset: int
    items: list[EventResponse]


class SourceResponse(BaseModel):
    """Schema for RSS source information."""

    name: str
    url: str
    country: str
    category: str
    poll_interval_seconds: int
    enabled: bool
