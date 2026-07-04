from app.models.event import Event
from app.models.notification import NotificationRule, User
from app.services.delivery import DeliveryService


def test_rule_engine_exact_match():
    event = Event(
        id=1,
        title="Test",
        country="US",
        source="RBI",
        category="Monetary Policy",
        event_hash="a",
    )
    user = User(id=1, telegram_chat_id="123", enabled=True)
    rule = NotificationRule(
        id=1, user_id=1, country="US", priority="high", enabled=True
    )

    users = {1: user}
    matched, priority = DeliveryService(None).evaluate_rules(event, [rule], users)

    assert len(matched) == 1
    assert matched[0].id == 1
    assert priority == "high"


def test_rule_engine_no_match():
    event = Event(id=1, title="Test", country="UK", source="BOE", event_hash="b")
    user = User(id=1, telegram_chat_id="123", enabled=True)
    rule = NotificationRule(
        id=1, user_id=1, country="US", priority="high", enabled=True
    )

    users = {1: user}
    matched, priority = DeliveryService(None).evaluate_rules(event, [rule], users)

    assert len(matched) == 0
    assert priority == "medium"


def test_rule_engine_keyword_match():
    event = Event(
        id=1, title="Inflation rises in Europe", summary="Prices go up.", event_hash="c"
    )
    user = User(id=1, telegram_chat_id="123", enabled=True)
    rule = NotificationRule(
        id=1, user_id=1, keyword="inflation", priority="critical", enabled=True
    )

    users = {1: user}
    matched, priority = DeliveryService(None).evaluate_rules(event, [rule], users)

    assert len(matched) == 1
    assert priority == "critical"


def test_rule_engine_multiple_rules_priority_resolution():
    event = Event(
        id=1,
        title="Fed hikes rates",
        country="US",
        source="Federal Reserve",
        event_hash="d",
    )
    user = User(id=1, telegram_chat_id="123", enabled=True)

    rule1 = NotificationRule(
        id=1, user_id=1, country="US", priority="low", enabled=True
    )
    rule2 = NotificationRule(
        id=2, user_id=1, source="Federal Reserve", priority="critical", enabled=True
    )

    users = {1: user}
    matched, priority = DeliveryService(None).evaluate_rules(
        event, [rule1, rule2], users
    )

    assert len(matched) == 1
    assert priority == "critical"
