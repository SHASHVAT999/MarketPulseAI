import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import get_settings
from app.models.event import Event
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
from app.services.intelligence.classification_service import ClassificationService
from app.services.intelligence.entity_service import EntityService
from app.services.intelligence.mapping_service import MappingService
from app.services.intelligence.topic_service import TopicService

logger = structlog.get_logger(__name__)


class KnowledgeService:
    """Orchestrates the deterministic intelligence extraction pipeline."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.settings = get_settings()
        self.entity_service = EntityService()
        self.topic_service = TopicService()
        self.mapping_service = MappingService()
        self.classification_service = ClassificationService()

    async def enrich_event(self, event_id: int) -> dict | None:
        """Run the event through the intelligence extraction pipeline.

        1. Entity Extraction
        2. Topic Classification
        3. Sector Inference
        4. Company Mapping
        5. Persist Intelligence
        """
        event = await self.session.get(Event, event_id)
        if not event:
            logger.warning("event_not_found_for_enrichment", event_id=event_id)
            return None

        full_text = f"{event.title} {event.summary or ''}"

        # 1. Fetch Taxonomies
        db_entities = (await self.session.execute(select(Entity))).scalars().all()
        db_topics = (await self.session.execute(select(Topic))).scalars().all()
        db_sectors = (await self.session.execute(select(Sector))).scalars().all()
        db_companies = (await self.session.execute(select(Company))).scalars().all()

        extracted_spans: list[str] = []
        mapped_entities = []
        mapped_companies = []

        # 2. Entity Extraction
        if self.settings.ENABLE_ENTITY_EXTRACTION:
            extracted_spans = self.entity_service.extract_raw_entities(full_text)
            mapped_entities = self.entity_service.map_entities(
                extracted_spans, list(db_entities)
            )

            for ent, conf, span in mapped_entities:
                event_ent = EventEntity(
                    event_id=event.id, entity_id=ent.id, confidence=conf, source=span
                )
                self.session.add(event_ent)

        # 3. Topic Classification
        matched_topics: list[Topic] = []
        if self.settings.ENABLE_TOPIC_CLASSIFICATION:
            matched_topics = self.topic_service.classify_text(
                full_text, list(db_topics)
            )
            for topic in matched_topics:
                event_topic = EventTopic(
                    event_id=event.id, topic_id=topic.id, confidence="rule_based"
                )
                self.session.add(event_topic)

        # 4. Sector Inference
        matched_sectors: list[Sector] = []
        if self.settings.ENABLE_SECTOR_MAPPING:
            matched_sectors = self.mapping_service.infer_sectors(
                matched_topics, list(db_sectors)
            )
            for sector in matched_sectors:
                event_sector = EventSector(
                    event_id=event.id, sector_id=sector.id, confidence="rule_based"
                )
                self.session.add(event_sector)

        # 5. Company Mapping
        if self.settings.ENABLE_COMPANY_MAPPING:
            mapped_companies = self.classification_service.map_companies(
                extracted_spans, matched_sectors, list(db_companies)
            )
            for comp, conf, span in mapped_companies:
                event_comp = EventCompany(
                    event_id=event.id,
                    company_id=comp.id,
                    confidence=conf,
                    reason=f"Matched '{span}'",
                )
                self.session.add(event_comp)

        # 6. Graph Relationships
        if self.settings.ENABLE_RELATIONSHIPS:
            from app.models.graph import EventRelationship
            from app.services.graph.knowledge_graph_service import KnowledgeGraphService

            graph_svc = KnowledgeGraphService(self.session)

            # Find relationships for matched topics
            for topic in matched_topics:
                rels = await graph_svc.find_neighbors("topic", topic.id)
                for rel in rels:
                    event_rel = EventRelationship(
                        event_id=event.id, relationship_id=rel.id, confidence=0.9
                    )
                    self.session.add(event_rel)

        await self.session.commit()
        logger.info("event_enriched", event_id=event.id)

        return {
            "entities": [ent.name for ent, _, _ in mapped_entities],
            "topics": [topic.name for topic in matched_topics],
            "sectors": [sector.name for sector in matched_sectors],
            "companies": [comp.name for comp, _, _ in mapped_companies],
            "confidence": 0.9,
        }
