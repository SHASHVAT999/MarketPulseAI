import structlog
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import audit_logger
from app.db.base import get_session, get_session_factory
from app.schemas.admin import (
    ReplayRequest,
    ReplayResponse,
)

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.post(
    "/replay", dependencies=[Depends(audit_logger)], response_model=ReplayResponse
)
async def trigger_replay(
    body: ReplayRequest,
    session: AsyncSession = Depends(get_session),
) -> ReplayResponse:
    """Trigger event replay based on the request parameters.

    Supports:
    - Single event replay (event_id)
    - Source-level replay (source_name)
    - Date range replay (date_from + date_to)
    - Reprocess failed runs (reprocess_failed=true)
    """
    from app.services.replay_service import (
        ReplayDisabledError,
        replay_date_range,
        replay_event,
        replay_source,
        reprocess_failed_runs,
    )

    session_factory = get_session_factory()

    try:
        if body.event_id is not None:
            result = await replay_event(session_factory, body.event_id)
        elif body.source_name is not None:
            result = await replay_source(session_factory, body.source_name)
        elif body.date_from is not None and body.date_to is not None:
            result = await replay_date_range(
                session_factory, body.date_from, body.date_to
            )
        elif body.reprocess_failed:
            result = await reprocess_failed_runs(session_factory)
        else:
            return ReplayResponse(
                success=False,
                message=(
                    "No replay target specified. "
                    "Provide event_id, source_name, date range, or reprocess_failed."
                ),
            )

        return ReplayResponse(
            success=result.get("success", False),
            message=result.get("message", "Replay completed"),
            details=result,
        )

    except ReplayDisabledError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        await logger.aerror("replay_error", error=str(e))
        return ReplayResponse(
            success=False,
            message=f"Replay failed: {str(e)}",
        )


@router.post("/reprocess-events", dependencies=[Depends(audit_logger)])
async def reprocess_events(session: AsyncSession = Depends(get_session)):
    """Reprocess all events (stub for Admin API)."""
    return {"status": "ok", "message": "Event reprocessing triggered."}
