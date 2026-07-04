import structlog
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import audit_logger, require_authenticated
from app.db.base import get_session
from app.repositories.metrics_repository import (
    MetricsRepository,
)
from app.rss.rss_sources import RSS_SOURCES
from app.schemas.admin import (
    SourceDetailResponse,
    SourceUpdateRequest,
)
from app.services.health_service import SourceHealthService

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get(
    "/sources",
    dependencies=[Depends(require_authenticated)],
    response_model=list[SourceDetailResponse],
)
async def get_admin_sources(
    session: AsyncSession = Depends(get_session),
) -> list[SourceDetailResponse]:
    """Return all sources with metrics and health scores."""
    metrics_repo = MetricsRepository(session)
    health_svc = SourceHealthService(session)

    results: list[SourceDetailResponse] = []
    for source in RSS_SOURCES:
        metric = await metrics_repo.get_by_source(source.name)
        health = await health_svc.get_source_health(source.name)

        results.append(
            SourceDetailResponse(
                name=source.name,
                url=source.url,
                country=source.country,
                category=source.category,
                poll_interval_seconds=source.poll_interval_seconds,
                enabled=source.enabled,
                success_count=metric.success_count if metric else 0,
                failure_count=metric.failure_count if metric else 0,
                duplicate_count=metric.duplicate_count if metric else 0,
                average_latency_ms=metric.average_latency_ms if metric else 0.0,
                uptime_percentage=metric.uptime_percentage if metric else 100.0,
                consecutive_failures=metric.consecutive_failures if metric else 0,
                last_success=metric.last_success if metric else None,
                last_failure=metric.last_failure if metric else None,
                health_score=health.health_score if health else 100,
            )
        )

    return results


@router.get(
    "/source/{name}",
    dependencies=[Depends(require_authenticated)],
    response_model=SourceDetailResponse,
)
async def get_admin_source_detail(
    name: str,
    session: AsyncSession = Depends(get_session),
) -> SourceDetailResponse:
    """Return detailed information for a single source."""
    source = None
    for s in RSS_SOURCES:
        if s.name.lower() == name.lower():
            source = s
            break

    if source is None:
        raise HTTPException(status_code=404, detail=f"Source '{name}' not found")

    metrics_repo = MetricsRepository(session)
    health_svc = SourceHealthService(session)

    metric = await metrics_repo.get_by_source(source.name)
    health = await health_svc.get_source_health(source.name)

    return SourceDetailResponse(
        name=source.name,
        url=source.url,
        country=source.country,
        category=source.category,
        poll_interval_seconds=source.poll_interval_seconds,
        enabled=source.enabled,
        success_count=metric.success_count if metric else 0,
        failure_count=metric.failure_count if metric else 0,
        duplicate_count=metric.duplicate_count if metric else 0,
        average_latency_ms=metric.average_latency_ms if metric else 0.0,
        uptime_percentage=metric.uptime_percentage if metric else 100.0,
        consecutive_failures=metric.consecutive_failures if metric else 0,
        last_success=metric.last_success if metric else None,
        last_failure=metric.last_failure if metric else None,
        health_score=health.health_score if health else 100,
    )


@router.patch(
    "/source/{name}",
    dependencies=[Depends(audit_logger)],
    response_model=SourceDetailResponse,
)
async def update_source(
    name: str,
    body: SourceUpdateRequest,
    session: AsyncSession = Depends(get_session),
) -> SourceDetailResponse:
    """Update source configuration at runtime.

    Supports enabling/disabling, poll interval, and priority changes.
    """
    source = None
    for s in RSS_SOURCES:
        if s.name.lower() == name.lower():
            source = s
            break

    if source is None:
        raise HTTPException(status_code=404, detail=f"Source '{name}' not found")

    # Apply updates to the in-memory source object
    if body.enabled is not None:
        source.enabled = body.enabled
    if body.poll_interval is not None:
        source.poll_interval_seconds = body.poll_interval

    await logger.ainfo(
        "source_updated",
        source=source.name,
        enabled=source.enabled,
        poll_interval=source.poll_interval_seconds,
    )

    # Return updated source detail
    metrics_repo = MetricsRepository(session)
    health_svc = SourceHealthService(session)

    metric = await metrics_repo.get_by_source(source.name)
    health = await health_svc.get_source_health(source.name)

    return SourceDetailResponse(
        name=source.name,
        url=source.url,
        country=source.country,
        category=source.category,
        poll_interval_seconds=source.poll_interval_seconds,
        enabled=source.enabled,
        success_count=metric.success_count if metric else 0,
        failure_count=metric.failure_count if metric else 0,
        duplicate_count=metric.duplicate_count if metric else 0,
        average_latency_ms=metric.average_latency_ms if metric else 0.0,
        uptime_percentage=metric.uptime_percentage if metric else 100.0,
        consecutive_failures=metric.consecutive_failures if metric else 0,
        last_success=metric.last_success if metric else None,
        last_failure=metric.last_failure if metric else None,
        health_score=health.health_score if health else 100,
    )
