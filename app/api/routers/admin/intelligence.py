import structlog
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import audit_logger, require_authenticated
from app.db.base import get_session
from app.models.intelligence import (
    Company,
    Entity,
    EventCompany,
    EventEntity,
    EventSector,
    EventTopic,
    Sector,
    Topic,
)
from app.schemas.intelligence import (
    CompanyCreate,
    CompanyImportSummary,
    CompanyResponse,
    EntityCreate,
    EntityResponse,
    EventIntelligenceResponse,
    SectorCreate,
    SectorResponse,
    TopicCreate,
    TopicResponse,
)

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get(
    "/entities",
    dependencies=[Depends(require_authenticated)],
    response_model=list[EntityResponse],
)
async def get_entities(session: AsyncSession = Depends(get_session)):
    """List all extracted entities."""
    result = await session.execute(select(Entity))
    return result.scalars().all()


@router.post(
    "/entities", dependencies=[Depends(audit_logger)], response_model=EntityResponse
)
async def create_entity(
    payload: EntityCreate, session: AsyncSession = Depends(get_session)
):
    """Manually add a known entity."""
    entity = Entity(**payload.model_dump())
    session.add(entity)
    await session.commit()
    await session.refresh(entity)
    return entity


@router.get(
    "/topics",
    dependencies=[Depends(require_authenticated)],
    response_model=list[TopicResponse],
)
async def get_topics(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Topic))
    return result.scalars().all()


@router.post(
    "/topics", dependencies=[Depends(audit_logger)], response_model=TopicResponse
)
async def create_topic(
    payload: TopicCreate, session: AsyncSession = Depends(get_session)
):
    topic = Topic(**payload.model_dump())
    session.add(topic)
    await session.commit()
    await session.refresh(topic)
    return topic


@router.get(
    "/sectors",
    dependencies=[Depends(require_authenticated)],
    response_model=list[SectorResponse],
)
async def get_sectors(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Sector))
    return result.scalars().all()


@router.post(
    "/sectors", dependencies=[Depends(audit_logger)], response_model=SectorResponse
)
async def create_sector(
    payload: SectorCreate, session: AsyncSession = Depends(get_session)
):
    sector = Sector(**payload.model_dump())
    session.add(sector)
    await session.commit()
    await session.refresh(sector)
    return sector


@router.get(
    "/companies",
    dependencies=[Depends(require_authenticated)],
    response_model=list[CompanyResponse],
)
async def get_companies(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Company))
    return result.scalars().all()


@router.post(
    "/companies", dependencies=[Depends(audit_logger)], response_model=CompanyResponse
)
async def create_company(
    payload: CompanyCreate, session: AsyncSession = Depends(get_session)
):
    company = Company(**payload.model_dump())
    session.add(company)
    await session.commit()
    await session.refresh(company)
    return company


@router.get(
    "/event/{event_id}/intelligence",
    dependencies=[Depends(require_authenticated)],
    response_model=EventIntelligenceResponse,
)
async def get_event_intelligence(
    event_id: int, session: AsyncSession = Depends(get_session)
):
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


@router.post(
    "/company-import",
    dependencies=[Depends(audit_logger)],
    response_model=CompanyImportSummary,
)
async def import_companies(session: AsyncSession = Depends(get_session)):
    """Run the NSE Company Import System."""
    from app.services.company_import.company_import_service import (
        CompanyImportService,
    )

    service = CompanyImportService(session)
    return await service.import_nse_companies()
