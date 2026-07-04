import time
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone

import structlog
from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import get_settings
from app.models.event import Event
from app.models.notification import DeliveryQueue, Notification, User
from app.services.delivery.providers.telegram import (
    DeliveryProviderError,
    TelegramProvider,
)

logger = structlog.get_logger(__name__)


class Dispatcher:
    """Queue processing, retries, backoff."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.settings = get_settings()
        self.telegram = TelegramProvider()
        self.backoff_intervals = [30, 60, 120]

    async def get_next_batch(self, limit: int = 10) -> Sequence[DeliveryQueue]:
        priority_order = case(
            (DeliveryQueue.priority == "critical", 1),
            (DeliveryQueue.priority == "high", 2),
            (DeliveryQueue.priority == "medium", 3),
            (DeliveryQueue.priority == "low", 4),
            else_=5,
        )
        now = datetime.now(timezone.utc)
        stmt = (
            select(DeliveryQueue)
            .where(DeliveryQueue.status == "pending", DeliveryQueue.scheduled_at <= now)
            .order_by(priority_order, DeliveryQueue.scheduled_at)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def process_queue_batch(self, batch_size: int = 10) -> int:
        if not self.settings.ENABLE_QUEUE:
            return 0

        items = await self.get_next_batch(limit=batch_size)
        if not items:
            return 0

        for item in items:
            item.status = "processing"
            await self.session.commit()
            await self._process_item(item)

        return len(items)

    async def _process_item(self, item: DeliveryQueue) -> None:
        event = await self.session.get(Event, item.event_id)
        if not event:
            await self._mark_failed(item, "Event not found")
            return

        stmt = select(Notification).where(
            Notification.event_id == item.event_id, Notification.status == "pending"
        )
        notifications = (await self.session.execute(stmt)).scalars().all()

        if not notifications:
            await self._mark_completed(item)
            return

        user_ids = [n.user_id for n in notifications]
        users: Sequence[User] = []
        if user_ids:
            users = (
                (await self.session.execute(select(User).where(User.id.in_(user_ids))))
                .scalars()
                .all()
            )
        user_map = {u.id: u for u in users}

        any_failures = False
        last_error = ""

        for notif in notifications:
            user = user_map.get(notif.user_id)
            if not user or not user.telegram_chat_id:
                notif.status = "failed"
                notif.message = "User has no Telegram Chat ID"
                continue

            notif.attempts += 1
            start_time = time.monotonic()

            try:
                # We already formatted the message in the notification.message field
                # but to be safe or if it's missing, we send the notification message.
                await self.telegram.send_message(
                    user.telegram_chat_id, notif.message or "", event.id
                )
                notif.status = "sent"
                notif.delivered_at = datetime.now(timezone.utc)
                notif.latency_ms = (time.monotonic() - start_time) * 1000.0
            except DeliveryProviderError as e:
                any_failures = True
                last_error = str(e)
                logger.warning(
                    "notification_delivery_failed", user_id=user.id, error=str(e)
                )

        if any_failures:
            await self._mark_failed(item, last_error)
        else:
            await self._mark_completed(item)

        await self.session.commit()

    async def _mark_completed(self, item: DeliveryQueue) -> None:
        item.status = "completed"
        item.processed_at = datetime.now(timezone.utc)
        item.error = None
        await self.session.commit()

    async def _mark_failed(self, item: DeliveryQueue, error: str) -> None:
        item.retry_count += 1
        item.error = error
        if item.retry_count > self.settings.MAX_NOTIFICATION_RETRIES:
            item.status = "failed"
            item.processed_at = datetime.now(timezone.utc)
        else:
            item.status = "pending"
            idx = min(item.retry_count - 1, len(self.backoff_intervals) - 1)
            backoff_seconds = self.backoff_intervals[idx]
            item.scheduled_at = datetime.now(timezone.utc) + timedelta(
                seconds=backoff_seconds
            )
        await self.session.commit()
