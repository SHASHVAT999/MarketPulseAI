import structlog
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.graph import Relationship

logger = structlog.get_logger(__name__)


class KnowledgeGraphService:
    """Core service for knowledge graph operations and neighborhood traversal."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def find_neighbors(
        self,
        node_type: str,
        node_id: int,
        relationship_type: str | None = None,
    ) -> list[Relationship]:
        """Find immediate neighbors connected to this node."""
        query = select(Relationship).where(
            or_(
                and_(
                    Relationship.source_type == node_type,
                    Relationship.source_id == node_id,
                ),
                and_(
                    Relationship.target_type == node_type,
                    Relationship.target_id == node_id,
                ),
            )
        )
        if relationship_type:
            query = query.where(Relationship.relationship_type == relationship_type)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_related_topics(
        self, node_type: str, node_id: int
    ) -> list[Relationship]:
        """Find immediate relationships pointing to or from topics."""
        query = select(Relationship).where(
            or_(
                and_(
                    Relationship.source_type == node_type,
                    Relationship.source_id == node_id,
                    Relationship.target_type == "topic",
                ),
                and_(
                    Relationship.target_type == node_type,
                    Relationship.target_id == node_id,
                    Relationship.source_type == "topic",
                ),
            )
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_related_companies(
        self, node_type: str, node_id: int
    ) -> list[Relationship]:
        """Find immediate relationships pointing to or from companies."""
        query = select(Relationship).where(
            or_(
                and_(
                    Relationship.source_type == node_type,
                    Relationship.source_id == node_id,
                    Relationship.target_type == "company",
                ),
                and_(
                    Relationship.target_type == node_type,
                    Relationship.target_id == node_id,
                    Relationship.source_type == "company",
                ),
            )
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())
