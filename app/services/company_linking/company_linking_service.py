import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.company_repository import CompanyRepository
from app.services.ai.schemas.reasoning_schema import ReasoningOutputSchema
from app.services.company_linking.company_resolver import CompanyResolverService

logger = structlog.get_logger(__name__)


class CompanyLinkingService:
    """Map AI reasoning companies to database Company records."""

    def __init__(self, session: AsyncSession):
        self._session = session
        self._repository = CompanyRepository(session)
        self._resolver = CompanyResolverService(self._repository)

    async def link_companies(
        self, event_id: int, ai_output: ReasoningOutputSchema
    ) -> dict:
        """Extract companies from AI output and link them to the event."""
        metrics = {
            "detected": 0,
            "resolved": 0,
            "skipped_unresolved": 0,
            "skipped_duplicate": 0,
            "failed": 0,
        }

        # 1. Extract unique companies from AI schema
        raw_companies = set()
        if ai_output.positive_companies:
            raw_companies.update(ai_output.positive_companies)
        if ai_output.negative_companies:
            raw_companies.update(ai_output.negative_companies)
        if ai_output.neutral_companies:
            raw_companies.update(ai_output.neutral_companies)

        metrics["detected"] = len(raw_companies)

        if not raw_companies:
            return metrics

        # 2. Resolve and Link
        for comp_str in raw_companies:
            try:
                resolved = await self._resolver.resolve_company(comp_str)

                if not resolved:
                    metrics["skipped_unresolved"] += 1
                    await logger.awarning(
                        "company_link_unresolved",
                        event_id=event_id,
                        company_str=comp_str,
                    )
                    continue

                # Check for existing link (idempotency)
                existing_link = await self._repository.get_event_company(
                    event_id, resolved.company.id
                )
                if existing_link:
                    metrics["skipped_duplicate"] += 1
                    await logger.adebug(
                        "company_link_skipped_duplicate",
                        event_id=event_id,
                        company_id=resolved.company.id,
                        company_str=comp_str,
                    )
                    continue

                # Create link
                self._repository.create_event_company(
                    event_id=event_id,
                    company_id=resolved.company.id,
                    confidence=f"{resolved.confidence:.2f}",
                    reason=(
                        f"Detected by AI reasoning as"
                        f" '{comp_str}' [{resolved.match_type}]"
                    ),
                )
                metrics["resolved"] += 1

                await logger.ainfo(
                    "company_link_created",
                    event_id=event_id,
                    company_id=resolved.company.id,
                    company_str=comp_str,
                    match_type=resolved.match_type,
                    confidence=resolved.confidence,
                )

            except Exception as e:
                metrics["failed"] += 1
                await logger.aerror(
                    "company_link_failed",
                    event_id=event_id,
                    company_str=comp_str,
                    error=str(e),
                )

        return metrics
