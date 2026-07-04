from collections.abc import Sequence
from datetime import datetime, timezone

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import get_settings
from app.models.event import Event
from app.models.notification import DeliveryQueue, Notification, NotificationRule, User
from app.services.delivery.formatter import Formatter

logger = structlog.get_logger(__name__)


class DeliveryService:
    """Orchestrates the business workflow for delivery."""

    PRIORITY_MAP = {
        "low": 1,
        "medium": 2,
        "high": 3,
        "critical": 4,
    }

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.settings = get_settings()

    def _matches(self, event: Event, rule: NotificationRule) -> bool:
        if not rule.enabled:
            return False
        if rule.country and (
            not event.country or rule.country.lower() != event.country.lower()
        ):
            return False
        if rule.source and (
            not event.source or rule.source.lower() != event.source.lower()
        ):
            return False
        if rule.category and (
            not event.category or rule.category.lower() != event.category.lower()
        ):
            return False
        if rule.keyword:
            kw = rule.keyword.lower()
            text_to_search = " ".join(
                filter(None, [event.title, event.summary, event.content])
            ).lower()
            if kw not in text_to_search:
                return False
        return True

    def evaluate_rules(
        self, event: Event, rules: Sequence[NotificationRule], users: dict[int, User]
    ) -> tuple[list[User], str]:
        matched_user_ids = set()
        highest_priority_val = 0
        highest_priority_str = "medium"

        for rule in rules:
            if self._matches(event, rule):
                user = users.get(rule.user_id)
                if user and user.enabled and user.telegram_chat_id:
                    matched_user_ids.add(user.id)
                    p_val = self.PRIORITY_MAP.get(rule.priority.lower(), 2)
                    if p_val > highest_priority_val:
                        highest_priority_val = p_val
                        highest_priority_str = rule.priority.lower()

        matched_users = [users[uid] for uid in matched_user_ids]
        return matched_users, highest_priority_str

    async def process_new_event(self, event_id: int) -> None:
        if not self.settings.ENABLE_RULES or not self.settings.ENABLE_NOTIFICATIONS:
            return

        event = await self.session.get(Event, event_id)
        if not event:
            await logger.awarning("notification_event_not_found", event_id=event_id)
            return

        rules = (
            (
                await self.session.execute(
                    select(NotificationRule).where(NotificationRule.enabled.is_(True))
                )
            )
            .scalars()
            .all()
        )
        if not rules:
            return

        all_users = (await self.session.execute(select(User))).scalars().all()
        users_map = {u.id: u for u in all_users}

        matched_users, priority = self.evaluate_rules(event, rules, users_map)
        if not matched_users:
            return

        message_text = Formatter.format_message(event)

        for user in matched_users:
            notification = Notification(
                event_id=event.id,
                user_id=user.id,
                status="pending",
                message=message_text,
            )
            self.session.add(notification)

        item = DeliveryQueue(
            event_id=event.id,
            priority=priority,
            status="pending",
            scheduled_at=datetime.now(timezone.utc),
        )
        self.session.add(item)
        await self.session.commit()

        await logger.ainfo(
            "event_queued_for_delivery",
            event_id=event.id,
            matched_users=len(matched_users),
            priority=priority,
        )
