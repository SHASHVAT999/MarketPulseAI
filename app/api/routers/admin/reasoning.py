import structlog
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import audit_logger, require_authenticated
from app.core.config.settings import get_settings
from app.db.base import get_session
from app.models.reasoning import ReasoningOutput, ReasoningRun
from app.schemas.admin import (
    ReasoningOutputResponse,
    ReasoningReplayRequest,
    ReasoningRunResponse,
    ReasoningStatsResponse,
    ReasoningValidationResponse,
)
from app.services.ai.cache.response_cache import ResponseCache
from app.services.ai.context_builder import ContextBuilder
from app.services.ai.orchestrator.ai_orchestrator import AIOrchestrator
from app.services.ai.scoring.reasoning_score import ReasoningScorer
from app.services.ai.validators.hallucination_validator import HallucinationValidator
from app.services.intelligence.knowledge_service import KnowledgeService

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("/reasoning/providers", dependencies=[Depends(require_authenticated)])
async def get_reasoning_providers():
    settings = get_settings()
    return {"order": settings.AI_PROVIDER_ORDER.split(",")}


@router.get(
    "/reasoning/runs",
    dependencies=[Depends(require_authenticated)],
    response_model=list[ReasoningRunResponse],
)
async def list_reasoning_runs(
    limit: int = 50, session: AsyncSession = Depends(get_session)
):
    """List recent reasoning runs with full metadata."""
    result = await session.execute(
        select(ReasoningRun).order_by(ReasoningRun.created_at.desc()).limit(limit)
    )
    return result.scalars().all()


@router.get(
    "/reasoning/output",
    dependencies=[Depends(require_authenticated)],
    response_model=list[ReasoningOutputResponse],
)
async def get_reasoning_outputs(
    limit: int = 50, session: AsyncSession = Depends(get_session)
):
    """List recent reasoning outputs."""
    result = await session.execute(
        select(ReasoningOutput).order_by(ReasoningOutput.created_at.desc()).limit(limit)
    )
    return result.scalars().all()


@router.get(
    "/reasoning/stats",
    dependencies=[Depends(require_authenticated)],
    response_model=ReasoningStatsResponse,
)
async def reasoning_stats(session: AsyncSession = Depends(get_session)):
    """Aggregate reasoning statistics with latency and hallucination metrics."""
    total_runs = await session.scalar(select(func.count(ReasoningRun.id))) or 0
    success_runs = (
        await session.scalar(
            select(func.count(ReasoningRun.id)).where(ReasoningRun.status == "success")
        )
        or 0
    )
    hallucination_runs = (
        await session.scalar(
            select(func.count(ReasoningRun.id)).where(
                ReasoningRun.status.like("hallucination:%")
            )
        )
        or 0
    )
    avg_latency = (
        await session.scalar(
            select(func.avg(ReasoningRun.latency_ms)).where(
                ReasoningRun.status == "success"
            )
        )
        or 0.0
    )
    total_outputs = await session.scalar(select(func.count(ReasoningOutput.id))) or 0

    return ReasoningStatsResponse(
        total_runs=total_runs,
        success_runs=success_runs,
        failed_runs=total_runs - success_runs,
        hallucination_runs=hallucination_runs,
        success_rate=(success_runs / total_runs) if total_runs > 0 else 0.0,
        avg_latency_ms=round(float(avg_latency), 2),
        total_outputs=total_outputs,
    )


@router.post("/reasoning/replay", dependencies=[Depends(audit_logger)])
async def replay_reasoning(
    body: ReasoningReplayRequest, session: AsyncSession = Depends(get_session)
):
    """Re-run the full reasoning pipeline for a specific event.

    Clears cache for the event, re-builds deterministic payload,
    and re-runs AI enrichment.
    """
    event_id = body.event_id

    # Clear cached reasoning for this event
    ResponseCache.clear()

    # Re-build deterministic payload
    k_svc = KnowledgeService(session)
    payload = await k_svc.enrich_event(event_id)
    if not payload:
        raise HTTPException(
            status_code=404, detail="Could not build deterministic payload"
        )

    # Re-run AI reasoning
    ai_svc = AIOrchestrator(session)
    out = await ai_svc.enrich_event(event_id, payload)
    if not out:
        raise HTTPException(status_code=500, detail="AI reasoning replay failed")

    return {"status": "ok", "message": f"Reasoning replayed for event {event_id}"}


@router.post(
    "/reasoning/validate",
    dependencies=[Depends(audit_logger)],
    response_model=ReasoningValidationResponse,
)
async def validate_reasoning(
    body: ReasoningReplayRequest, session: AsyncSession = Depends(get_session)
):
    """Validate existing reasoning output for an event.

    Runs hallucination checks and scoring on the most recent output.
    """
    event_id = body.event_id

    # Get the latest reasoning output
    result = await session.execute(
        select(ReasoningOutput)
        .where(ReasoningOutput.event_id == event_id)
        .order_by(ReasoningOutput.created_at.desc())
        .limit(1)
    )
    output_row = result.scalars().first()
    if not output_row:
        raise HTTPException(
            status_code=404,
            detail=f"No reasoning output found for event {event_id}",
        )

    # Build context for validation
    k_svc = KnowledgeService(session)
    det_payload = await k_svc.enrich_event(event_id)
    if not det_payload:
        det_payload = {}

    context_builder = ContextBuilder(session)
    context = await context_builder.build_context(event_id, det_payload)

    # Re-parse the output from payload
    from app.services.ai.schemas.reasoning_schema import ReasoningOutputSchema

    try:
        parsed = ReasoningOutputSchema(**(output_row.payload or {}))
    except Exception:
        return ReasoningValidationResponse(
            event_id=event_id,
            is_valid=False,
            failures=["Could not parse stored payload into schema"],
            scores={},
        )

    # Validate
    val_result = HallucinationValidator.validate_detailed(parsed, context)
    scores = ReasoningScorer.score(parsed, context)

    return ReasoningValidationResponse(
        event_id=event_id,
        is_valid=val_result.is_valid,
        failures=val_result.failures,
        scores=scores,
    )


@router.post("/reasoning/cache/clear", dependencies=[Depends(audit_logger)])
async def clear_reasoning_cache():
    ResponseCache.clear()
    return {"status": "ok", "message": "Reasoning cache cleared"}


@router.get(
    "/reasoning/{event_id}",
    dependencies=[Depends(require_authenticated)],
    response_model=ReasoningOutputResponse,
)
async def get_event_reasoning(
    event_id: int, session: AsyncSession = Depends(get_session)
):
    """Get the latest reasoning output for a specific event."""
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


@router.post("/reasoning/{event_id}/trigger", dependencies=[Depends(audit_logger)])
async def trigger_ai_reasoning(
    event_id: int, session: AsyncSession = Depends(get_session)
):
    """Trigger AI reasoning for a specific event."""
    k_svc = KnowledgeService(session)
    payload = await k_svc.enrich_event(event_id)
    if not payload:
        raise HTTPException(
            status_code=404, detail="Could not build deterministic payload"
        )

    ai_svc = AIOrchestrator(session)
    out = await ai_svc.enrich_event(event_id, payload)
    if not out:
        raise HTTPException(status_code=500, detail="AI generation failed")
    return out
