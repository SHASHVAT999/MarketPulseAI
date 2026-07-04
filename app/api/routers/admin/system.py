import psutil
import structlog
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_authenticated
from app.core.config.settings import get_settings
from app.db.base import get_engine, get_session
from app.repositories.metrics_repository import (
    MetricsRepository,
)
from app.schemas.admin import (
    IngestionRunResponse,
    SystemHealthResponse,
)

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get(
    "/health",
    dependencies=[Depends(require_authenticated)],
    response_model=SystemHealthResponse,
)
async def get_system_health(
    session: AsyncSession = Depends(get_session),
) -> SystemHealthResponse:
    """Return detailed system health including DB and scheduler status."""
    settings = get_settings()
    svc = MetricsRepository(session)

    # Check database connectivity
    db_status = "connected"
    try:
        engine = get_engine()
        async with engine.connect() as conn:
            await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
    except Exception:
        db_status = "disconnected"

    scheduler_info = await svc.get_scheduler_uptime()
    memory = psutil.virtual_memory()

    return SystemHealthResponse(
        status="ok" if db_status == "connected" else "degraded",
        database=db_status,
        database_type=settings.DATABASE_TYPE,
        scheduler_running=scheduler_info.get("running", False),
        scheduler_job_count=scheduler_info.get("job_count", 0),
        uptime_info=scheduler_info,
        system={
            "memory_used_mb": round(memory.used / 1024 / 1024, 1),
            "memory_total_mb": round(memory.total / 1024 / 1024, 1),
            "memory_percent": memory.percent,
            "cpu_percent": psutil.cpu_percent(interval=0),
        },
    )


@router.get(
    "/ingestion-runs",
    dependencies=[Depends(require_authenticated)],
    response_model=list[IngestionRunResponse],
)
async def get_ingestion_runs(
    limit: int = 20,
    session: AsyncSession = Depends(get_session),
) -> list[IngestionRunResponse]:
    """Return recent ingestion run history."""
    run_repo = MetricsRepository(session)
    runs = await run_repo.get_recent(limit=limit)
    return [IngestionRunResponse.model_validate(r) for r in runs]
