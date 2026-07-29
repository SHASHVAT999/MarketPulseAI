"""Public-facing intelligence and company endpoints for the frontend.

These endpoints expose read-only data that the frontend needs
without requiring admin authentication.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_session
from app.models.intelligence import (
    Company,
    EventCompany,
    EventEntity,
    EventSector,
    EventTopic,
)
from app.models.reasoning import ReasoningOutput
from app.schemas.company_intelligence import CompanyIntelligence
from app.schemas.intelligence import (
    CompanyResponse,
    EventIntelligenceResponse,
)
from app.services.company_intelligence.company_intelligence_service import (
    CompanyIntelligenceService,
)

router = APIRouter(tags=["intelligence"])


# ---------------------------------------------------------------------------
# Event Intelligence (public read-only)
# ---------------------------------------------------------------------------


@router.get(
    "/events/{event_id}/intelligence",
    response_model=EventIntelligenceResponse,
)
async def get_event_intelligence(
    event_id: int, session: AsyncSession = Depends(get_session)
):
    """Return intelligence data (entities, topics, sectors, companies) for an event."""
    ent_res = await session.execute(
        select(EventEntity).where(EventEntity.event_id == event_id)
    )
    top_res = await session.execute(
        select(EventTopic).where(EventTopic.event_id == event_id)
    )
    sec_res = await session.execute(
        select(EventSector).where(EventSector.event_id == event_id)
    )
    comp_res = await session.execute(
        select(EventCompany).where(EventCompany.event_id == event_id)
    )

    return EventIntelligenceResponse(
        event_id=event_id,
        entities=[
            {"entity_id": e.entity_id, "confidence": e.confidence}
            for e in ent_res.scalars().all()
        ],
        topics=[
            {"topic_id": t.topic_id, "confidence": t.confidence}
            for t in top_res.scalars().all()
        ],
        sectors=[
            {"sector_id": s.sector_id, "confidence": s.confidence}
            for s in sec_res.scalars().all()
        ],
        companies=[
            {"company_id": c.company_id, "confidence": c.confidence}
            for c in comp_res.scalars().all()
        ],
    )


# ---------------------------------------------------------------------------
# Event Reasoning (public read-only)
# ---------------------------------------------------------------------------


@router.get("/events/{event_id}/reasoning")
async def get_event_reasoning(
    event_id: int, session: AsyncSession = Depends(get_session)
):
    """Return the latest AI reasoning output for an event."""
    result = await session.execute(
        select(ReasoningOutput)
        .where(ReasoningOutput.event_id == event_id)
        .order_by(ReasoningOutput.created_at.desc())
        .limit(1)
    )
    output = result.scalars().first()
    if not output:
        raise HTTPException(
            status_code=404,
            detail=f"No reasoning output for event {event_id}",
        )
    return output


# ---------------------------------------------------------------------------
# Companies (public read-only)
# ---------------------------------------------------------------------------


@router.get("/companies", response_model=list[CompanyResponse])
async def list_companies(
    limit: int = Query(default=100, ge=1, le=500, description="Max results"),
    session: AsyncSession = Depends(get_session),
):
    """List all tracked companies."""
    result = await session.execute(select(Company).limit(limit))
    return result.scalars().all()


@router.get("/companies/{company_id}/events")
async def get_company_events(
    company_id: int,
    limit: int = Query(default=20, ge=1, le=100, description="Max results"),
    session: AsyncSession = Depends(get_session),
):
    """Return events linked to a specific company."""
    from app.models.event import Event

    result = await session.execute(
        select(Event)
        .join(EventCompany, Event.id == EventCompany.event_id)
        .where(EventCompany.company_id == company_id)
        .order_by(Event.published_at.desc())
        .limit(limit)
    )
    events = result.scalars().all()
    return [
        {
            "id": e.id,
            "uuid": e.uuid,
            "title": e.title,
            "summary": e.summary,
            "source": e.source,
            "category": e.category,
            "published_at": e.published_at.isoformat() if e.published_at else None,
        }
        for e in events
    ]


@router.get("/companies/{identifier}/intelligence", response_model=CompanyIntelligence)
async def get_company_intelligence_endpoint(
    identifier: str,
    days_back: int = Query(
        default=30, ge=0, description="Include events from last N days (0 for all time)"
    ),
    max_events: int = Query(
        default=50,
        ge=1,
        le=200,
        description="Max events to aggregate",
    ),
    session: AsyncSession = Depends(get_session),
):
    """Get aggregated intelligence for a company by name, ticker, or alias."""
    svc = CompanyIntelligenceService(session)
    intel = await svc.get_company_intelligence(
        identifier, days_back=days_back, max_events=max_events
    )
    if not intel:
        raise HTTPException(
            status_code=404, detail=f"Company not found for identifier: {identifier}"
        )
    return intel
