import pytest

from app.models.intelligence import Company, Entity, Sector, Topic
from app.services.intelligence.classification_service import ClassificationService
from app.services.intelligence.entity_service import EntityService
from app.services.intelligence.mapping_service import MappingService
from app.services.intelligence.topic_service import TopicService


def test_entity_extraction():
    svc = EntityService()
    spans = svc.extract_raw_entities("Federal Reserve and Apple are in USA.")

    # Check that NER caught 'Federal Reserve' and 'Apple'
    # The exact casing and match might vary based on the spaCy model's output
    assert any("Federal Reserve" in s for s in spans)
    assert any("Apple" in s for s in spans)


def test_entity_mapping():
    svc = EntityService()
    db_entities = [
        Entity(
            id=1, name="Federal Reserve", type="CentralBank", aliases=["Fed", "The Fed"]
        )
    ]
    mapped = svc.map_entities(["Fed", "Apple"], db_entities)
    assert len(mapped) == 1
    ent, conf, span = mapped[0]
    assert ent.id == 1
    assert conf == "alias_match"


def test_entity_mapping_fuzzy():
    svc = EntityService()
    db_entities = [Entity(id=1, name="Federal Reserve", type="CentralBank", aliases=[])]
    # 'Federl Reserve' is a typo that should fuzzy match
    mapped = svc.map_entities(["Federl Reserve", "Apple"], db_entities)
    assert len(mapped) == 1
    ent, conf, span = mapped[0]
    assert ent.id == 1
    assert conf == "fuzzy_match"


def test_topic_classification():
    svc = TopicService()
    db_topics = [Topic(id=1, name="Interest Rates"), Topic(id=2, name="Technology")]
    matched = svc.classify_text(
        "The central bank hiked interest rates yesterday.", db_topics
    )
    assert len(matched) == 1
    assert matched[0].name == "Interest Rates"


def test_topic_classification_empty():
    svc = TopicService()
    assert svc.classify_text("", []) == []


def test_mapping_service():
    svc = MappingService()
    db_sectors = [Sector(id=1, name="Banking"), Sector(id=2, name="Technology")]
    topics = [Topic(id=1, name="Interest Rates")]
    inferred = svc.infer_sectors(topics, db_sectors)
    assert len(inferred) == 1
    assert inferred[0].name == "Banking"


def test_mapping_service_empty():
    svc = MappingService()
    assert svc.infer_sectors([], []) == []


def test_classification_service():
    svc = ClassificationService()
    db_companies = [
        Company(
            id=1,
            ticker="HDFC",
            name="HDFC Bank",
            sector_id=1,
            aliases=["HDFC Bank Ltd"],
        )
    ]
    sectors = [Sector(id=1, name="Banking")]
    mapped = svc.map_companies(["HDFC Bank"], sectors, db_companies)
    assert len(mapped) == 1
    comp, conf, span = mapped[0]
    assert comp.id == 1
    assert conf == "exact_match"


def test_classification_service_ticker():
    svc = ClassificationService()
    db_companies = [
        Company(id=1, ticker="AAPL", name="Apple Inc.", sector_id=2, aliases=[])
    ]
    sectors = [Sector(id=2, name="Technology")]
    mapped = svc.map_companies(["$AAPL"], sectors, db_companies)
    assert len(mapped) == 1
    comp, conf, span = mapped[0]
    assert conf == "exact_ticker_match"


@pytest.mark.asyncio
async def test_knowledge_service_enrich_event(db_session):
    from sqlalchemy import select

    from app.models.event import Event
    from app.models.intelligence import (
        EventCompany,
        EventEntity,
        EventSector,
        EventTopic,
    )
    from app.services.intelligence.knowledge_service import KnowledgeService

    event = Event(
        title="Federal Reserve hikes rates. HDFC Bank reacts.",
        source="Test",
        country="US",
        category="Policy",
        event_hash="test",
    )
    db_session.add(event)

    ent = Entity(name="Federal Reserve", type="CentralBank", aliases=["Fed"])
    db_session.add(ent)

    topic = Topic(name="Interest Rates")
    db_session.add(topic)

    sector = Sector(name="Banking")
    db_session.add(sector)

    await db_session.commit()

    # Need sector_id populated, fetch it
    await db_session.refresh(sector)
    comp = Company(ticker="HDFC", name="HDFC Bank", sector_id=sector.id, aliases=[])
    db_session.add(comp)
    await db_session.commit()

    svc = KnowledgeService(db_session)
    await svc.enrich_event(event.id)

    event_ents = (
        (
            await db_session.execute(
                select(EventEntity).where(EventEntity.event_id == event.id)
            )
        )
        .scalars()
        .all()
    )
    assert len(event_ents) == 1
    assert event_ents[0].entity_id == ent.id

    event_topics = (
        (
            await db_session.execute(
                select(EventTopic).where(EventTopic.event_id == event.id)
            )
        )
        .scalars()
        .all()
    )
    assert len(event_topics) == 1
    assert event_topics[0].topic_id == topic.id

    event_sectors = (
        (
            await db_session.execute(
                select(EventSector).where(EventSector.event_id == event.id)
            )
        )
        .scalars()
        .all()
    )
    assert len(event_sectors) == 1
    assert event_sectors[0].sector_id == sector.id

    event_comps = (
        (
            await db_session.execute(
                select(EventCompany).where(EventCompany.event_id == event.id)
            )
        )
        .scalars()
        .all()
    )
    assert len(event_comps) == 1
    assert event_comps[0].company_id == comp.id


@pytest.mark.asyncio
async def test_knowledge_service_enrich_event_not_found(db_session):
    from app.services.intelligence.knowledge_service import KnowledgeService

    svc = KnowledgeService(db_session)
    await svc.enrich_event(9999)  # Should not raise


@pytest.mark.asyncio
async def test_knowledge_service_enrich_event_no_settings(db_session):
    from app.core.config.settings import get_settings

    settings = get_settings()
    settings.ENABLE_ENTITY_EXTRACTION = False
    settings.ENABLE_TOPIC_CLASSIFICATION = False
    settings.ENABLE_SECTOR_MAPPING = False
    settings.ENABLE_COMPANY_MAPPING = False

    from app.models.event import Event
    from app.services.intelligence.knowledge_service import KnowledgeService

    event = Event(
        title="Test", source="Test", country="US", category="Policy", event_hash="test2"
    )
    db_session.add(event)
    await db_session.commit()

    svc = KnowledgeService(db_session)
    await svc.enrich_event(event.id)
    # Should run cleanly without inserting anything

    settings.ENABLE_ENTITY_EXTRACTION = True
    settings.ENABLE_TOPIC_CLASSIFICATION = True
    settings.ENABLE_SECTOR_MAPPING = True
    settings.ENABLE_COMPANY_MAPPING = True
