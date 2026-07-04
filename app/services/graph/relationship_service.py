import structlog
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.graph import Direction, Relationship, RelationshipType
from app.models.intelligence import Sector, Topic

logger = structlog.get_logger(__name__)


class RelationshipService:
    """Manages CRUD operations and seed data for market relationships."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add_relationship(
        self,
        source_type: str,
        source_id: int,
        target_type: str,
        target_id: int,
        relationship_type: str,
        direction: str,
        strength: float | None = None,
        confidence: float = 1.0,
        description: str | None = None,
    ) -> Relationship:
        """Add a new relationship or update an existing one."""
        existing = (
            await self.session.execute(
                select(Relationship).where(
                    and_(
                        Relationship.source_type == source_type,
                        Relationship.source_id == source_id,
                        Relationship.target_type == target_type,
                        Relationship.target_id == target_id,
                        Relationship.relationship_type == relationship_type,
                    )
                )
            )
        ).scalar_one_or_none()

        if existing:
            existing.direction = direction
            if strength is not None:
                existing.strength = strength
            existing.confidence = confidence
            existing.description = description
            return existing

        rel = Relationship(
            source_type=source_type,
            source_id=source_id,
            target_type=target_type,
            target_id=target_id,
            relationship_type=relationship_type,
            direction=direction,
            strength=strength,
            confidence=confidence,
            description=description,
        )
        self.session.add(rel)
        return rel

    async def _get_or_create_topic(self, name: str) -> Topic:
        t = (
            await self.session.execute(select(Topic).where(Topic.name == name))
        ).scalar_one_or_none()
        if not t:
            t = Topic(name=name)
            self.session.add(t)
            await self.session.flush()
        return t

    async def _get_or_create_sector(self, name: str) -> Sector:
        s = (
            await self.session.execute(select(Sector).where(Sector.name == name))
        ).scalar_one_or_none()
        if not s:
            s = Sector(name=name)
            self.session.add(s)
            await self.session.flush()
        return s

    async def load_seed_data(self) -> None:
        """Load deterministic seed mappings for the knowledge graph."""
        seeds = [
            (
                "Interest Rates",
                [
                    ("Banking", Direction.POSITIVE),
                    ("NBFC", Direction.NEGATIVE),
                    ("Real Estate", Direction.NEGATIVE),
                    ("Insurance", Direction.POSITIVE),
                ],
            ),
            (
                "Oil Prices",
                [
                    ("Aviation", Direction.NEGATIVE),
                    ("Chemicals", Direction.POSITIVE),
                    ("Energy", Direction.POSITIVE),
                    ("Paints", Direction.NEGATIVE),
                ],
            ),
            (
                "Tariffs",
                [
                    ("Exporters", Direction.NEGATIVE),
                    ("Domestic Manufacturing", Direction.POSITIVE),
                    ("Steel", Direction.POSITIVE),
                ],
            ),
            (
                "Semiconductors",
                [
                    ("Electronics", Direction.POSITIVE),
                    ("AI", Direction.POSITIVE),
                    ("Data Centers", Direction.POSITIVE),
                    ("Chip Manufacturing", Direction.POSITIVE),
                ],
            ),
        ]

        for topic_name, sector_mappings in seeds:
            topic = await self._get_or_create_topic(topic_name)
            for sector_name, direction in sector_mappings:
                sector = await self._get_or_create_sector(sector_name)

                await self.add_relationship(
                    source_type="topic",
                    source_id=topic.id,
                    target_type="sector",
                    target_id=sector.id,
                    relationship_type=RelationshipType.AFFECTS,
                    direction=direction,
                    confidence=0.9,
                    description=f"{topic_name} affects {sector_name}",
                )
        await self.session.commit()
        await logger.ainfo("graph_seed_data_loaded")
