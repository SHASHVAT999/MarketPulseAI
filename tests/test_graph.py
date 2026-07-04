import pytest

from app.models.graph import Direction, RelationshipType
from app.models.intelligence import Company, Sector, Topic
from app.services.graph.inference_service import InferenceService
from app.services.graph.knowledge_graph_service import KnowledgeGraphService
from app.services.graph.path_service import PathService
from app.services.graph.relationship_service import RelationshipService


@pytest.mark.asyncio
async def test_relationship_service(db_session):
    svc = RelationshipService(db_session)
    rel1 = await svc.add_relationship(
        "topic", 1, "sector", 2, RelationshipType.AFFECTS, Direction.POSITIVE, 0.8
    )
    await db_session.flush()
    assert rel1.id is not None
    assert rel1.direction == Direction.POSITIVE
    assert rel1.strength == 0.8

    # Update existing
    rel2 = await svc.add_relationship(
        "topic",
        1,
        "sector",
        2,
        RelationshipType.AFFECTS,
        Direction.NEGATIVE,
        0.9,
        0.9,
        "desc",
    )
    assert rel1.id == rel2.id
    assert rel2.direction == Direction.NEGATIVE
    assert rel2.strength == 0.9
    assert rel2.confidence == 0.9
    assert rel2.description == "desc"

    await svc.load_seed_data()


@pytest.mark.asyncio
async def test_knowledge_graph_service(db_session):
    svc = RelationshipService(db_session)
    await svc.load_seed_data()

    graph = KnowledgeGraphService(db_session)

    from sqlalchemy import select

    topic = (
        await db_session.execute(select(Topic).where(Topic.name == "Interest Rates"))
    ).scalar_one()

    neighbors = await graph.find_neighbors("topic", topic.id)
    assert len(neighbors) == 4

    topics = await graph.get_related_topics("sector", neighbors[0].target_id)
    assert len(topics) >= 1

    # test related companies
    comp = Company(name="Test", ticker="TST", sector_id=neighbors[0].target_id)
    db_session.add(comp)
    await db_session.commit()

    await svc.add_relationship(
        "company",
        comp.id,
        "topic",
        topic.id,
        RelationshipType.RELATED_TO,
        Direction.NEUTRAL,
    )

    comps = await graph.get_related_companies("topic", topic.id)
    assert len(comps) == 1


@pytest.mark.asyncio
async def test_path_service(db_session):
    svc = RelationshipService(db_session)

    await svc.add_relationship(
        "A", 1, "B", 1, RelationshipType.RELATED_TO, Direction.NEUTRAL
    )
    await svc.add_relationship(
        "B", 1, "C", 1, RelationshipType.RELATED_TO, Direction.NEUTRAL
    )
    await db_session.commit()

    path_svc = PathService(db_session)
    paths = await path_svc.find_paths("A", 1, "C", 1, max_hops=3)
    assert len(paths) == 1
    assert paths[0].hop_count == 2
    assert len(paths[0].path_json) == 3

    # Check cache
    paths_cache = await path_svc.find_paths("A", 1, "C", 1)
    assert len(paths_cache) == 1

    await path_svc.clear_cache()
    paths_cleared = await path_svc.find_paths("A", 1, "C", 1)
    assert len(paths_cleared) == 1  # Should be recreated


@pytest.mark.asyncio
async def test_inference_service(db_session):
    rel_svc = RelationshipService(db_session)
    topic = Topic(name="Test Topic")
    sector = Sector(name="Test Sector")
    db_session.add(topic)
    db_session.add(sector)
    await db_session.flush()

    comp = Company(name="Test Co", ticker="TCO", sector_id=sector.id)
    db_session.add(comp)
    await db_session.flush()

    await rel_svc.add_relationship(
        "topic",
        topic.id,
        "sector",
        sector.id,
        RelationshipType.AFFECTS,
        Direction.POSITIVE,
    )
    # also add backward relationship for coverage
    await rel_svc.add_relationship(
        "sector",
        sector.id,
        "topic",
        topic.id,
        RelationshipType.AFFECTS,
        Direction.NEGATIVE,
    )
    await db_session.commit()

    inf_svc = InferenceService(db_session)

    s_impact = await inf_svc.find_sector_impact(topic.id)
    assert sector.id in s_impact

    c_impact = await inf_svc.find_company_impact(topic.id)
    assert comp.id in c_impact
    assert c_impact[comp.id] == Direction.POSITIVE

    await rel_svc.add_relationship(
        "sector",
        sector.id,
        "company",
        comp.id,
        RelationshipType.PART_OF,
        Direction.NEUTRAL,
    )
    await db_session.commit()

    effects = await inf_svc.infer_second_order_effects("topic", topic.id)
    assert any(
        rel.target_type == "company" and rel.target_id == comp.id for rel in effects
    )
