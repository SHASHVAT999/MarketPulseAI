"""RSS sources listing endpoint."""

from fastapi import APIRouter

from app.rss.rss_sources import RSS_SOURCES
from app.schemas.event import SourceResponse

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("", response_model=list[SourceResponse])
async def list_sources() -> list[SourceResponse]:
    """Return all configured RSS sources.

    Returns:
        List of source configurations with their status.
    """
    return [
        SourceResponse(
            name=s.name,
            url=s.url,
            country=s.country,
            category=s.category,
            poll_interval_seconds=s.poll_interval_seconds,
            enabled=s.enabled,
        )
        for s in RSS_SOURCES
    ]
