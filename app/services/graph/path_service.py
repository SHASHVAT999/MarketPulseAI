import structlog
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.graph import KnowledgePath
from app.services.graph.knowledge_graph_service import KnowledgeGraphService

logger = structlog.get_logger(__name__)


class PathService:
    """Discovers and caches paths between entities in the knowledge graph."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.graph = KnowledgeGraphService(session)

    async def find_paths(
        self,
        start_type: str,
        start_id: int,
        end_type: str,
        end_id: int,
        max_hops: int = 4,
    ) -> list[KnowledgePath]:
        """Discover paths between two nodes using BFS."""

        # Check cache first
        existing = (
            (
                await self.session.execute(
                    select(KnowledgePath).where(
                        and_(
                            KnowledgePath.source_type == start_type,
                            KnowledgePath.source_id == start_id,
                            KnowledgePath.target_type == end_type,
                            KnowledgePath.target_id == end_id,
                        )
                    )
                )
            )
            .scalars()
            .all()
        )

        if existing:
            return list(existing)

        # BFS
        # Each path stores (node_type, node_id, relationship_id_reached_by).
        queue: list[list[tuple[str, int, int | None]]] = [
            [(start_type, start_id, None)]
        ]
        paths_found = []

        while queue:
            path = queue.pop(0)
            if len(path) - 1 > max_hops:
                continue

            curr_type, curr_id, _ = path[-1]

            if curr_type == end_type and curr_id == end_id and len(path) > 1:
                # Build JSON path representation
                path_json = []
                for node_type, node_id, rel_id in path:
                    node_data: dict = {"type": node_type, "id": node_id}
                    if rel_id:
                        node_data["relationship_id"] = rel_id
                    path_json.append(node_data)

                kp = KnowledgePath(
                    source_type=start_type,
                    source_id=start_id,
                    target_type=end_type,
                    target_id=end_id,
                    hop_count=len(path) - 1,
                    path_json=path_json,
                )
                self.session.add(kp)
                paths_found.append(kp)
                continue

            neighbors = await self.graph.find_neighbors(curr_type, curr_id)
            for rel in neighbors:
                # determine the other side of the relationship
                if rel.source_type == curr_type and rel.source_id == curr_id:
                    next_node = (rel.target_type, rel.target_id, rel.id)
                else:
                    next_node = (rel.source_type, rel.source_id, rel.id)

                # prevent cycles
                if any(n[0] == next_node[0] and n[1] == next_node[1] for n in path):
                    continue

                new_path = list(path)
                new_path.append(next_node)
                queue.append(new_path)

        await self.session.commit()
        return paths_found

    async def clear_cache(self) -> None:
        """Clear all cached knowledge paths."""
        from sqlalchemy import delete

        await self.session.execute(delete(KnowledgePath))
        await self.session.commit()
        await logger.ainfo("knowledge_paths_cleared")
