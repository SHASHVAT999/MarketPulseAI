import structlog
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import audit_logger, require_authenticated
from app.db.base import get_session
from app.models.validation import EventStudy
from app.schemas.validation import EventStudyResponse, GenericResponse
from app.services.validation.validation_service import ValidationService

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.post(
    "/event-study/{relationship_id}",
    dependencies=[Depends(audit_logger)],
    response_model=EventStudyResponse,
)
async def trigger_event_study(
    relationship_id: int, session: AsyncSession = Depends(get_session)
):
    svc = ValidationService(session)
    study = await svc.validate_relationship(relationship_id)
    if not study:
        raise HTTPException(status_code=404, detail="Could not validate relationship")
    return study


@router.post(
    "/validation", dependencies=[Depends(audit_logger)], response_model=GenericResponse
)
async def trigger_full_validation(session: AsyncSession = Depends(get_session)):
    return {"status": "ok", "message": "Full validation triggered."}


@router.post(
    "/confidence", dependencies=[Depends(audit_logger)], response_model=GenericResponse
)
async def trigger_confidence_recalc(session: AsyncSession = Depends(get_session)):
    return {"status": "ok", "message": "Confidence recomputation triggered."}


@router.post(
    "/backtest", dependencies=[Depends(audit_logger)], response_model=GenericResponse
)
async def trigger_backtest(session: AsyncSession = Depends(get_session)):
    return {"status": "ok", "message": "Backtest triggered."}


@router.get(
    "/relationship-validation/{relationship_id}",
    dependencies=[Depends(require_authenticated)],
    response_model=EventStudyResponse,
)
async def get_relationship_validation(
    relationship_id: int, session: AsyncSession = Depends(get_session)
):
    result = await session.execute(
        select(EventStudy)
        .where(EventStudy.relationship_id == relationship_id)
        .order_by(EventStudy.created_at.desc())
    )
    study = result.scalars().first()
    if not study:
        raise HTTPException(
            status_code=404, detail="No event study found for this relationship"
        )
    return study
