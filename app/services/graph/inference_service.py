import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.graph import Direction, Relationship, RelationshipType
from app.models.intelligence import Company
from app.services.graph.knowledge_graph_service import KnowledgeGraphService
from app.services.graph.path_service import PathService

logger = structlog.get_logger(__name__)


class InferenceService:
    """Infers impacts and higher-order effects using the knowledge graph."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.graph = KnowledgeGraphService(session)
        self.path_svc = PathService(session)

    async def find_sector_impact(self, topic_id: int) -> dict[int, Direction]:
        """Find how a topic affects different sectors (first order)."""
        impacts: dict[int, Direction] = {}
        rels = await self.graph.find_neighbors(
            "topic", topic_id, RelationshipType.AFFECTS
        )

        for rel in rels:
            if (
                rel.source_type == "topic"
                and rel.source_id == topic_id
                and rel.target_type == "sector"
            ):
                impacts[rel.target_id] = Direction(rel.direction)
            elif (
                rel.target_type == "topic"
                and rel.target_id == topic_id
                and rel.source_type == "sector"
            ):
                # For now, assume AFFECTS points from cause to affected target.
                pass

        return impacts

    async def find_company_impact(self, topic_id: int) -> dict[int, Direction]:
        """Infer how a topic affects companies (second order through sectors)."""
        sector_impacts = await self.find_sector_impact(topic_id)

        company_impacts: dict[int, Direction] = {}
        for sector_id, direction in sector_impacts.items():
            # Find companies in this sector
            comps = (
                (
                    await self.session.execute(
                        select(Company).where(Company.sector_id == sector_id)
                    )
                )
                .scalars()
                .all()
            )

            for c in comps:
                company_impacts[c.id] = direction

        return company_impacts

    async def infer_second_order_effects(
        self, node_type: str, node_id: int
    ) -> list[Relationship]:
        """Find all relationships that connect to nodes exactly 2 hops away."""
        neighbors = await self.graph.find_neighbors(node_type, node_id)
        second_order_rels = []
        visited = {(node_type, node_id)}

        for rel in neighbors:
            other_type = (
                rel.target_type
                if rel.source_type == node_type and rel.source_id == node_id
                else rel.source_type
            )
            other_id = (
                rel.target_id
                if rel.source_type == node_type and rel.source_id == node_id
                else rel.source_id
            )

            visited.add((other_type, other_id))

            # Find neighbors of neighbor
            second_neighbors = await self.graph.find_neighbors(other_type, other_id)
            for s_rel in second_neighbors:
                s_other_type = (
                    s_rel.target_type
                    if s_rel.source_type == other_type and s_rel.source_id == other_id
                    else s_rel.source_type
                )
                s_other_id = (
                    s_rel.target_id
                    if s_rel.source_type == other_type and s_rel.source_id == other_id
                    else s_rel.source_id
                )

                if (s_other_type, s_other_id) not in visited:
                    visited.add((s_other_type, s_other_id))
                    second_order_rels.append(s_rel)

        return second_order_rels
