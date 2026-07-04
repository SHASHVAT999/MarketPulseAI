"""Event API endpoints with filtering, pagination, and sorting."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_session
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventFilters, EventListResponse, EventResponse

router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=EventListResponse)
async def list_events(
    limit: int = Query(default=20, ge=1, le=100, description="Max results"),
    offset: int = Query(default=0, ge=0, description="Results to skip"),
    country: str | None = Query(default=None, description="Filter by country"),
    source: str | None = Query(default=None, description="Filter by source"),
    date_from: datetime | None = Query(default=None, description="Start date"),
    date_to: datetime | None = Query(default=None, description="End date"),
    sort_by: str = Query(
        default="published_at",
        description="Sort column",
        pattern="^(published_at|created_at|source|id)$",
    ),
    sort_order: str = Query(
        default="desc",
        description="Sort direction",
        pattern="^(asc|desc)$",
    ),
    session: AsyncSession = Depends(get_session),
) -> EventListResponse:
    """List events with optional filters and pagination.

    Returns paginated results with total count.
    """
    filters = EventFilters(
        country=country,
        source=source,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    repo = EventRepository(session)

    total = await repo.count(filters)
    items = await repo.list(filters=filters, limit=limit, offset=offset)

    return EventListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[EventResponse.model_validate(e) for e in items],
    )


@router.get("/latest", response_model=EventListResponse)
async def list_latest_events(
    limit: int = Query(default=20, ge=1, le=100, description="Max results"),
    session: AsyncSession = Depends(get_session),
) -> EventListResponse:
    """Return the most recently published events."""
    filters = EventFilters(sort_by="published_at", sort_order="desc")
    repo = EventRepository(session)

    total = await repo.count()
    items = await repo.list(filters=filters, limit=limit, offset=0)

    return EventListResponse(
        total=total,
        limit=limit,
        offset=0,
        items=[EventResponse.model_validate(e) for e in items],
    )


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    session: AsyncSession = Depends(get_session),
) -> EventResponse:
    """Fetch a single event by its ID.

    Raises:
        HTTPException: 404 if the event is not found.
    """
    repo = EventRepository(session)
    event = await repo.get(event_id)

    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    return EventResponse.model_validate(event)
