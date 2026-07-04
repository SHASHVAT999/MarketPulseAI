import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.graph import Relationship
from app.models.validation import EventReturn, EventStudy, HistoricalEvent
from app.services.validation.backtest_service import BacktestService
from app.services.validation.confidence_service import ConfidenceService
from app.services.validation.event_study_service import EventStudyService

logger = structlog.get_logger(__name__)


class ValidationService:
    """Orchestrates historical market validation for knowledge graph relationships."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.backtest = BacktestService(session)
        self.study_svc = EventStudyService(session)

    async def validate_relationship(self, relationship_id: int) -> EventStudy | None:
        """Runs a validation pass on a relationship and updates the graph."""
        # 1. Get all historical events that triggered this relationship
        hist_events = (
            (
                await self.session.execute(
                    select(HistoricalEvent).where(
                        HistoricalEvent.relationship_id == relationship_id
                    )
                )
            )
            .scalars()
            .all()
        )

        if not hist_events:
            return None

        rel = await self.session.get(Relationship, relationship_id)
        if not rel:
            return None

        # 2. Fetch existing EventReturns for those historical events.
        event_ids = [e.event_id for e in hist_events]
        if not event_ids:
            return None

        returns = (
            (
                await self.session.execute(
                    select(EventReturn).where(EventReturn.event_id.in_(event_ids))
                )
            )
            .scalars()
            .all()
        )

        # 3. Run Event Study
        study = await self.study_svc.run_event_study(relationship_id, returns)

        # 4. Update Knowledge Graph Relationship
        rel.historical_support = study.confidence_score
        rel.combined_score = ConfidenceService.combine_scores(
            rel.confidence, rel.historical_support if rel.historical_support else 0.0
        )

        await self.session.commit()
        await logger.ainfo(
            "relationship_validated",
            relationship_id=relationship_id,
            historical_support=rel.historical_support,
            combined_score=rel.combined_score,
        )
        return study
