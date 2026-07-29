"""Ingestion service — orchestration layer over the RSS fetcher.

When ENABLE_METRICS is True, each ingestion run is tracked via
IngestionRun records and per-source SourceMetric records are updated.
"""

import time
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config.settings import get_settings
from app.repositories.metrics_repository import MetricsRepository
from app.rss.rss_fetcher import run_pipeline
from app.rss.rss_sources import RSSSource, get_enabled_sources

logger = structlog.get_logger(__name__)


async def run_ingestion(
    session_factory: async_sessionmaker[AsyncSession],
    sources: list[RSSSource] | None = None,
) -> list[dict[str, Any]]:
    """Execute the ingestion pipeline for the given (or all enabled) sources.

    Opens its own database session so it can be called from the scheduler
    or from an API endpoint independently.

    When ENABLE_METRICS is True:
    - Creates an IngestionRun record at start
    - Updates SourceMetric records after each source processes
    - Finalizes the IngestionRun with aggregated statistics

    Args:
        session_factory: SQLAlchemy async session factory.
        sources: Optional list of sources. Defaults to all enabled sources.

    Returns:
        List of per-source statistics dictionaries.
    """
    settings = get_settings()
    active_sources = get_enabled_sources() if sources is None else sources

    if not active_sources:
        await logger.awarning("no_sources_enabled")
        return []

    await logger.ainfo(
        "ingestion_started",
        source_count=len(active_sources),
    )

    start_time = time.monotonic()
    run_id: int | None = None

    # Start tracking the ingestion run
    if settings.ENABLE_METRICS:
        async with session_factory() as session:
            metrics_svc = MetricsRepository(session)
            run = await metrics_svc.start_run(sources_polled=len(active_sources))
            run_id = run.id
            await session.commit()

    # Execute the pipeline
    stats = await run_pipeline(active_sources, session_factory)

    # Trigger intelligence enrichment and notifications for new events
    if (
        settings.ENABLE_NOTIFICATIONS
        or settings.ENABLE_ENTITY_EXTRACTION
        or settings.ENABLE_AI
    ):
        from app.services.ai.orchestrator.ai_orchestrator import AIOrchestrator
        from app.services.delivery import DeliveryService
        from app.services.intelligence.knowledge_service import KnowledgeService

        for source_stat in stats:
            for event_id in source_stat.get("inserted_event_ids", []):
                deterministic_payload = None
                # 1. Intelligence Enrichment
                try:
                    async with session_factory() as session:
                        knowledge_svc = KnowledgeService(session)
                        deterministic_payload = await knowledge_svc.enrich_event(
                            event_id
                        )
                except Exception as e:
                    await logger.aerror(
                        "intelligence_enrichment_error", event_id=event_id, error=str(e)
                    )

                # 1.5. AI Enrichment
                if settings.ENABLE_AI and deterministic_payload:
                    try:
                        async with session_factory() as session:
                            ai_orchestrator = AIOrchestrator(session)
                            ai_output = await ai_orchestrator.enrich_event(
                                event_id, deterministic_payload
                            )

                            # 1.6 Company Linking
                            if ai_output:
                                from app.services.company_linking.company_linking_service import (  # noqa: E501
                                    CompanyLinkingService,
                                )

                                linker = CompanyLinkingService(session)
                                await linker.link_companies(event_id, ai_output)
                                await session.commit()

                    except Exception as e:
                        await logger.aerror(
                            "ai_enrichment_error", event_id=event_id, error=str(e)
                        )

                # 2. Notifications
                if settings.ENABLE_NOTIFICATIONS:
                    try:
                        async with session_factory() as session:
                            notif_svc = DeliveryService(session)
                            await notif_svc.process_new_event(event_id)
                    except Exception as e:
                        await logger.aerror(
                            "notification_process_error",
                            event_id=event_id,
                            error=str(e),
                        )

    # Update source metrics and finalize the run
    if settings.ENABLE_METRICS:
        async with session_factory() as session:
            metrics_svc = MetricsRepository(session)

            for source_stat in stats:
                source_name = str(source_stat.get("source", ""))
                errors = int(source_stat.get("errors", 0))
                latency = float(source_stat.get("latency_ms", 0))
                inserted = int(source_stat.get("inserted", 0))
                duplicates = int(source_stat.get("duplicates", 0))

                if errors > 0 and inserted == 0:
                    await metrics_svc.record_failure(
                        source_name,
                        error_message=f"Errors: {errors}",
                    )
                else:
                    await metrics_svc.record_success(
                        source_name,
                        latency_ms=latency,
                        duplicates=duplicates,
                        events_inserted=inserted,
                    )

            # Finalize the ingestion run
            if run_id is not None:
                total_inserted = sum(int(s.get("inserted", 0)) for s in stats)
                total_dupes = sum(int(s.get("duplicates", 0)) for s in stats)
                total_errors = sum(int(s.get("errors", 0)) for s in stats)
                total_found = sum(int(s.get("entries_found", 0)) for s in stats)
                sources_failed = sum(
                    1
                    for s in stats
                    if int(s.get("errors", 0)) > 0 and int(s.get("inserted", 0)) == 0
                )

                status = "completed"
                if sources_failed == len(stats):
                    status = "failed"
                elif sources_failed > 0:
                    status = "partial"

                await metrics_svc.finish_run(
                    run_id,
                    sources_failed=sources_failed,
                    events_found=total_found,
                    events_inserted=total_inserted,
                    duplicates=total_dupes,
                    errors=total_errors,
                    status=status,
                )

            await session.commit()

    elapsed_ms = round((time.monotonic() - start_time) * 1000, 2)
    await logger.ainfo(
        "ingestion_finished",
        duration_ms=elapsed_ms,
        run_id=run_id,
    )
    return stats
