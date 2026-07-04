import structlog
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import audit_logger, require_authenticated
from app.db.base import get_session
from app.models.graph import Relationship
from app.schemas.graph import (
    ImpactResponse,
    PathRequest,
    PathResponse,
    RelationshipCreate,
    RelationshipResponse,
)
from app.services.graph.inference_service import InferenceService
from app.services.graph.path_service import PathService
from app.services.graph.relationship_service import RelationshipService

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get(
    "/relationships",
    dependencies=[Depends(require_authenticated)],
    response_model=list[RelationshipResponse],
)
async def get_relationships(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Relationship))
    return result.scalars().all()


@router.post(
    "/relationships",
    dependencies=[Depends(audit_logger)],
    response_model=RelationshipResponse,
)
async def create_relationship(
    payload: RelationshipCreate, session: AsyncSession = Depends(get_session)
):
    svc = RelationshipService(session)
    rel = await svc.add_relationship(**payload.model_dump())
    await session.commit()
    await session.refresh(rel)
    return rel


@router.get(
    "/relationship/{id}",
    dependencies=[Depends(require_authenticated)],
    response_model=RelationshipResponse,
)
async def get_relationship(id: int, session: AsyncSession = Depends(get_session)):
    rel = await session.get(Relationship, id)
    if not rel:
        raise HTTPException(status_code=404, detail="Relationship not found")
    return rel


@router.post(
    "/path", dependencies=[Depends(audit_logger)], response_model=list[PathResponse]
)
async def find_paths(req: PathRequest, session: AsyncSession = Depends(get_session)):
    svc = PathService(session)
    paths = await svc.find_paths(
        req.start_type, req.start_id, req.end_type, req.end_id, max_hops=req.max_hops
    )
    return [{"hop_count": p.hop_count, "path_json": p.path_json} for p in paths]


@router.get(
    "/topic-impact/{topic_id}",
    dependencies=[Depends(require_authenticated)],
    response_model=ImpactResponse,
)
async def get_topic_impact(topic_id: int, session: AsyncSession = Depends(get_session)):
    svc = InferenceService(session)
    impacts = await svc.find_sector_impact(topic_id)
    return {"impacts": {k: v.value for k, v in impacts.items()}}


@router.get(
    "/company-impact/{topic_id}",
    dependencies=[Depends(require_authenticated)],
    response_model=ImpactResponse,
)
async def get_company_impact(
    topic_id: int, session: AsyncSession = Depends(get_session)
):
    svc = InferenceService(session)
    impacts = await svc.find_company_impact(topic_id)
    return {"impacts": {k: v.value for k, v in impacts.items()}}


@router.post("/rebuild-graph", dependencies=[Depends(audit_logger)])
async def rebuild_graph(session: AsyncSession = Depends(get_session)):
    rel_svc = RelationshipService(session)
    await rel_svc.load_seed_data()

    path_svc = PathService(session)
    await path_svc.clear_cache()

    return {"status": "ok", "message": "Graph rebuilt successfully."}
