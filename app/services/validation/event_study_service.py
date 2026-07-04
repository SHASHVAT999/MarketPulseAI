from typing import Sequence

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.validation import EventReturn, EventStudy
from app.services.validation.confidence_service import ConfidenceService
from app.services.validation.statistics_service import StatisticsService

logger = structlog.get_logger(__name__)


class EventStudyService:
    """Calculates event study statistics across multiple event returns."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def run_event_study(
        self, relationship_id: int, returns: Sequence[EventReturn]
    ) -> EventStudy:
        """Run an event study over a set of returns for a relationship."""
        if not returns:
            return EventStudy(relationship_id=relationship_id, sample_size=0)

        abnormal_returns = [
            r.abnormal_return for r in returns if r.abnormal_return is not None
        ]

        sample_size = len(abnormal_returns)
        if sample_size == 0:
            return EventStudy(relationship_id=relationship_id, sample_size=0)

        avg_ret = StatisticsService.average(abnormal_returns)
        med_ret = StatisticsService.median(abnormal_returns)
        std_dev = StatisticsService.std_dev(abnormal_returns)

        positive_count = sum(1 for r in abnormal_returns if r > 0)
        positive_ratio = positive_count / sample_size
        negative_ratio = 1.0 - positive_ratio

        p_value = StatisticsService.p_value_one_sample(abnormal_returns, pop_mean=0.0)

        confidence = ConfidenceService.calculate_historical_support(
            sample_size=sample_size,
            average_return=avg_ret,
            p_value=p_value,
            positive_ratio=positive_ratio,
        )

        study = EventStudy(
            relationship_id=relationship_id,
            sample_size=sample_size,
            average_return=avg_ret,
            median_return=med_ret,
            std_dev=std_dev,
            positive_ratio=positive_ratio,
            negative_ratio=negative_ratio,
            p_value=p_value,
            confidence_score=confidence,
        )

        self.session.add(study)
        return study
