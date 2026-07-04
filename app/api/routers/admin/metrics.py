import structlog
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_authenticated
from app.db.base import get_session
from app.repositories.metrics_repository import MetricsRepository
from app.schemas.admin import (
    StatsResponse,
    SystemMetricsResponse,
)

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get(
    "/metrics",
    dependencies=[Depends(require_authenticated)],
    response_model=SystemMetricsResponse,
)
async def get_metrics(
    session: AsyncSession = Depends(get_session),
) -> SystemMetricsResponse:
    """Return system-wide observability metrics.

    Includes events per hour/day, ingestion success rate,
    latency distribution, and duplicates per day.
    """
    svc = MetricsRepository(session)

    return SystemMetricsResponse(
        events_per_hour=await svc.get_events_per_hour(),
        events_per_day=await svc.get_events_per_day(),
        ingestion_success_rate=await svc.get_ingestion_success_rate(),
        latency_distribution=await svc.get_latency_distribution(),
        duplicates_per_day=await svc.get_duplicates_per_day(),
    )


@router.get(
    "/stats",
    dependencies=[Depends(require_authenticated)],
    response_model=StatsResponse,
)
async def get_stats(
    session: AsyncSession = Depends(get_session),
) -> StatsResponse:
    """Return aggregate dashboard-level statistics."""
    svc = MetricsRepository(session)

    system_stats = await svc.get_system_stats()
    sources_online = await svc.get_sources_online()
    sources_failing = await svc.get_sources_failing()

    return StatsResponse(
        total_events=system_stats.get("total_events", 0),
        total_sources_tracked=system_stats.get("total_sources_tracked", 0),
        events_last_24h=system_stats.get("events_last_24h", 0),
        latest_run=system_stats.get("latest_run"),
        sources_online=sources_online,
        sources_failing=sources_failing,
        system=system_stats.get("system", {}),
    )
