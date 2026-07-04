"""Builds the complete market context object for AI reasoning prompts.

Collects all deterministic knowledge — entities, topics, sectors, companies,
graph relationships, and historical event studies — into a single context
dict that Jinja prompts can render.

Design principle: AI reasons ONLY over data produced by the deterministic
intelligence layer.  The context builder never fabricates data.
"""

from typing import Any, Dict, List

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.graph import EventRelationship, Relationship
from app.models.intelligence import (
    Company,
    Entity,
    EventCompany,
    EventEntity,
    EventSector,
    EventTopic,
    Sector,
    Topic,
)
from app.models.validation import EventStudy

logger = structlog.get_logger(__name__)


class ContextBuilder:
    """Builds the context object for the AI reasoning engine.

    Gathers every piece of deterministic intelligence attached to an event
    so the LLM can enrich — but never replace — it.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def build_context(
        self, event_id: int, deterministic_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Collect all deterministic knowledge for the prompt.

        Args:
            event_id: Primary key of the event to contextualise.
            deterministic_data: Pre-computed intelligence dict with keys
                ``entities``, ``topics``, ``sectors``, ``companies``,
                ``confidence``.

        Returns:
            A dict ready for Jinja template rendering.  Empty dict if the
            event does not exist.
        """
        event = await self.session.get(Event, event_id)
        if not event:
            return {}

        # --- Graph relationships linked to this event -----------------------
        relationships = await self._get_event_relationships(event_id)
        rel_descriptions = [self._format_relationship(rel) for rel in relationships]

        # --- Historical event studies linked via relationships ---------------
        relationship_ids = [rel.id for rel in relationships]
        historical_studies = await self._get_historical_studies(relationship_ids)
        study_descriptions = [self._format_study(study) for study in historical_studies]

        # --- Resolve entity / company / sector names from the DB if the
        #     caller only passed IDs (fallback to deterministic_data names) ---
        entity_names = deterministic_data.get("entities", [])
        topic_names = deterministic_data.get("topics", [])
        sector_names = deterministic_data.get("sectors", [])
        company_names = deterministic_data.get("companies", [])

        # If caller passed names already we use them; otherwise resolve from
        # event-link tables (defensive).
        if not entity_names:
            entity_names = await self._resolve_entity_names(event_id)
        if not topic_names:
            topic_names = await self._resolve_topic_names(event_id)
        if not sector_names:
            sector_names = await self._resolve_sector_names(event_id)
        if not company_names:
            company_names = await self._resolve_company_names(event_id)

        context: Dict[str, Any] = {
            "event_title": event.title,
            "event_content": event.content or event.summary or "",
            "entities": entity_names,
            "topics": topic_names,
            "sectors": sector_names,
            "companies": company_names,
            "historical_confidence": deterministic_data.get("confidence", 0.0),
            "relationships": rel_descriptions,
            "historical_studies": study_descriptions,
        }
        return context

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    async def _get_event_relationships(self, event_id: int) -> List[Relationship]:
        """Return all Relationship rows linked to *event_id*."""
        stmt = (
            select(Relationship)
            .join(
                EventRelationship,
                EventRelationship.relationship_id == Relationship.id,
            )
            .where(EventRelationship.event_id == event_id)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def _get_historical_studies(
        self, relationship_ids: List[int]
    ) -> List[EventStudy]:
        """Fetch event studies linked to the given relationship IDs.

        This ensures historical analogues are grounded — only studies
        connected to relationships that the deterministic layer already
        associated with the event are included.
        """
        if not relationship_ids:
            return []

        stmt = (
            select(EventStudy)
            .where(EventStudy.relationship_id.in_(relationship_ids))
            .order_by(EventStudy.created_at.desc())
            .limit(10)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # --- Name resolution helpers ------------------------------------------

    async def _resolve_entity_names(self, event_id: int) -> List[str]:
        stmt = (
            select(Entity.name)
            .join(EventEntity, EventEntity.entity_id == Entity.id)
            .where(EventEntity.event_id == event_id)
        )
        result = await self.session.execute(stmt)
        return [row[0] for row in result.all()]

    async def _resolve_topic_names(self, event_id: int) -> List[str]:
        stmt = (
            select(Topic.name)
            .join(EventTopic, EventTopic.topic_id == Topic.id)
            .where(EventTopic.event_id == event_id)
        )
        result = await self.session.execute(stmt)
        return [row[0] for row in result.all()]

    async def _resolve_sector_names(self, event_id: int) -> List[str]:
        stmt = (
            select(Sector.name)
            .join(EventSector, EventSector.sector_id == Sector.id)
            .where(EventSector.event_id == event_id)
        )
        result = await self.session.execute(stmt)
        return [row[0] for row in result.all()]

    async def _resolve_company_names(self, event_id: int) -> List[str]:
        stmt = (
            select(Company.name)
            .join(EventCompany, EventCompany.company_id == Company.id)
            .where(EventCompany.event_id == event_id)
        )
        result = await self.session.execute(stmt)
        return [row[0] for row in result.all()]

    # --- Formatting helpers -----------------------------------------------

    @staticmethod
    def _format_relationship(rel: Relationship) -> str:
        """Human-readable one-liner for a graph relationship."""
        desc = f" — {rel.description}" if rel.description else ""
        return (
            f"{rel.source_type}:{rel.source_id} "
            f"{rel.relationship_type} "
            f"{rel.target_type}:{rel.target_id} "
            f"(confidence: {rel.confidence}){desc}"
        )

    @staticmethod
    def _format_study(study: EventStudy) -> str:
        """Human-readable one-liner for a historical event study."""
        return (
            f"relationship_id={study.relationship_id} → "
            f"avg_return: {study.average_return}, "
            f"p_value: {study.p_value}, "
            f"sample_size: {study.sample_size}, "
            f"confidence: {study.confidence_score}"
        )
