"""Company Intelligence Service — aggregates per-company intelligence.

Produces a CompanyIntelligence object by aggregating existing Event
Intelligence (EventCompany linkages + ReasoningOutput payloads).

Design principles:
- No LLM calls — pure aggregation over validated intelligence.
- No writes — read-only service.
- No duplicate storage — references existing tables.
- Callable internally without API routes.
"""

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reasoning import ReasoningOutput
from app.repositories.company_repository import CompanyRepository
from app.schemas.company_intelligence import (
    CompanyEvent,
    CompanyIntelligence,
    DriverItem,
)
from app.schemas.intelligence import CompanyResponse

logger = structlog.get_logger(__name__)


class CompanyIntelligenceService:
    """Aggregates existing Event Intelligence into a per-company view.

    Usage:
        async with session_factory() as session:
            svc = CompanyIntelligenceService(session)
            intel = await svc.get_company_intelligence("Reliance Industries")
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = CompanyRepository(session)

    async def get_company_intelligence(
        self,
        identifier: str,
        days_back: int = 30,
        max_events: int = 50,
    ) -> CompanyIntelligence | None:
        """Produce a Company Intelligence aggregate for the given identifier.

        Args:
            identifier: Company name, ticker, or alias.
            days_back: Only include events from the last N days.
                       Set to 0 for all-time.
            max_events: Maximum number of events to aggregate.

        Returns:
            CompanyIntelligence object, or None if company not found.
        """
        # 1. Resolve company
        company = await self._repo.find_by_name(identifier)
        if not company:
            logger.info(
                "company_not_found",
                identifier=identifier,
            )
            return None

        # 2. Fetch linked events
        event_pairs = await self._repo.get_linked_events(
            company.id, days_back=days_back, limit=max_events
        )

        if not event_pairs:
            # Company exists but no events linked
            return CompanyIntelligence(
                company=CompanyResponse.model_validate(company),
                event_count=0,
            )

        # 3. Batch-fetch reasoning payloads
        event_ids = [event.id for event, _ in event_pairs]
        reasoning_map = await self._repo.get_reasoning_for_events(event_ids)

        # 4. Aggregate intelligence
        company_events: list[CompanyEvent] = []
        positive_drivers: list[DriverItem] = []
        negative_drivers: list[DriverItem] = []
        all_sectors: set[str] = set()
        all_watch_items: set[str] = set()
        confidence_values: list[float] = []
        latest_update = None

        company_name_lower = company.name.lower()
        company_aliases_lower = [a.lower() for a in (company.aliases or [])]
        company_ticker_lower = company.ticker.lower()

        for event, event_company in event_pairs:
            reasoning = reasoning_map.get(event.id)
            payload = self._extract_payload(reasoning)

            # Determine impact direction from reasoning payload
            impact_direction = self._determine_impact_direction(
                payload,
                company_name_lower,
                company_aliases_lower,
                company_ticker_lower,
            )

            # Build CompanyEvent
            company_events.append(
                CompanyEvent(
                    event_id=event.id,
                    title=event.title,
                    source=event.source,
                    published_at=event.published_at,
                    market_outlook=payload.get("market_outlook"),
                    confidence=payload.get("confidence"),
                    impact_direction=impact_direction,
                    biggest_takeaway=payload.get("biggest_takeaway"),
                )
            )

            # Extract drivers
            self._extract_drivers(
                payload,
                event,
                impact_direction,
                positive_drivers,
                negative_drivers,
            )

            # Collect sectors and watch items
            for sector in payload.get("affected_sectors", []):
                if isinstance(sector, str) and sector.strip():
                    all_sectors.add(sector.strip())

            for item in payload.get("things_to_watch", []):
                if isinstance(item, str) and item.strip():
                    all_watch_items.add(item.strip())

            # Collect confidence for averaging
            conf = payload.get("confidence")
            if isinstance(conf, (int, float)):
                confidence_values.append(float(conf))

            # Track latest update
            if event.published_at:
                if latest_update is None or event.published_at > latest_update:
                    latest_update = event.published_at

        # 5. Compute overall assessment
        overall_assessment = self._compute_assessment(
            positive_drivers, negative_drivers
        )

        # 6. Compute weighted average confidence
        avg_confidence = (
            round(sum(confidence_values) / len(confidence_values), 1)
            if confidence_values
            else 0.0
        )

        return CompanyIntelligence(
            company=CompanyResponse.model_validate(company),
            active_events=company_events,
            positive_drivers=positive_drivers,
            negative_drivers=negative_drivers,
            overall_assessment=overall_assessment,
            confidence=avg_confidence,
            affected_sectors=sorted(all_sectors),
            things_to_watch=sorted(all_watch_items),
            latest_update=latest_update,
            event_count=len(company_events),
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_payload(reasoning: ReasoningOutput | None) -> dict:
        """Safely extract the payload dict from a ReasoningOutput."""
        if reasoning is None:
            return {}
        if reasoning.payload and isinstance(reasoning.payload, dict):
            return reasoning.payload
        return {}

    @staticmethod
    def _determine_impact_direction(
        payload: dict,
        company_name_lower: str,
        company_aliases_lower: list[str],
        company_ticker_lower: str,
    ) -> str:
        """Check if the company appears in positive/negative/neutral lists."""
        if not payload:
            return "neutral"

        identifiers = [company_name_lower, company_ticker_lower] + company_aliases_lower

        positive_companies = [
            c.lower()
            for c in payload.get("positive_companies", [])
            if isinstance(c, str)
        ]
        negative_companies = [
            c.lower()
            for c in payload.get("negative_companies", [])
            if isinstance(c, str)
        ]

        for ident in identifiers:
            if any(ident in pc or pc in ident for pc in positive_companies):
                return "positive"
            if any(ident in nc or nc in ident for nc in negative_companies):
                return "negative"

        return "neutral"

    @staticmethod
    def _extract_drivers(
        payload: dict,
        event,  # type: ignore[no-untyped-def]
        impact_direction: str,
        positive_drivers: list[DriverItem],
        negative_drivers: list[DriverItem],
    ) -> None:
        """Extract driver items from reasoning risks/opportunities."""
        if not payload:
            return

        # Positive drivers from opportunities
        if impact_direction in ("positive", "neutral"):
            for opp in payload.get("opportunities", []):
                if isinstance(opp, dict) and opp.get("description"):
                    positive_drivers.append(
                        DriverItem(
                            description=opp["description"],
                            impact=opp.get("impact", "Medium"),
                            source_event_id=event.id,
                            source_event_title=event.title,
                        )
                    )

        # Negative drivers from risks
        if impact_direction in ("negative", "neutral"):
            for risk in payload.get("risks", []):
                if isinstance(risk, dict) and risk.get("description"):
                    negative_drivers.append(
                        DriverItem(
                            description=risk["description"],
                            impact=risk.get("impact", "Medium"),
                            source_event_id=event.id,
                            source_event_title=event.title,
                        )
                    )

        # If explicitly positive, also extract biggest_takeaway as a driver
        if impact_direction == "positive" and payload.get("biggest_takeaway"):
            positive_drivers.append(
                DriverItem(
                    description=payload["biggest_takeaway"],
                    impact="High",
                    source_event_id=event.id,
                    source_event_title=event.title,
                )
            )

        # If explicitly negative, also extract biggest_takeaway as a driver
        if impact_direction == "negative" and payload.get("biggest_takeaway"):
            negative_drivers.append(
                DriverItem(
                    description=payload["biggest_takeaway"],
                    impact="High",
                    source_event_id=event.id,
                    source_event_title=event.title,
                )
            )

    @staticmethod
    def _compute_assessment(
        positive_drivers: list[DriverItem],
        negative_drivers: list[DriverItem],
    ) -> str:
        """Compute the overall assessment from driver counts.

        Returns:
            "Bullish"  — positive drivers significantly outweigh negative
            "Bearish"  — negative drivers significantly outweigh positive
            "Mixed"    — both positive and negative drivers present
            "Neutral"  — no drivers or insufficient data
        """
        pos = len(positive_drivers)
        neg = len(negative_drivers)

        if pos == 0 and neg == 0:
            return "Neutral"

        total = pos + neg
        pos_ratio = pos / total

        if pos_ratio >= 0.7:
            return "Bullish"
        elif pos_ratio <= 0.3:
            return "Bearish"
        else:
            return "Mixed"
