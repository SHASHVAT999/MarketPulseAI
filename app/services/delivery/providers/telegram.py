import structlog
from telegram import Bot
from telegram.error import TelegramError

from app.core.config.settings import get_settings
from app.models.event import Event
from app.services.delivery.formatter import Formatter

logger = structlog.get_logger(__name__)


class DeliveryProviderError(Exception):
    """Exception raised for errors in a delivery provider."""

    pass


class TelegramProvider:
    """Communicates with Telegram delivery channel."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.bot = None
        if self.settings.TELEGRAM_BOT_TOKEN:
            self.bot = Bot(token=self.settings.TELEGRAM_BOT_TOKEN)

    async def send_message(
        self, chat_id: str, message: str, event_id: int | None = None
    ) -> None:
        if not self.bot:
            await logger.awarning("telegram_bot_disabled", reason="No token configured")
            return

        if not self.settings.ENABLE_NOTIFICATIONS:
            await logger.ainfo(
                "telegram_notifications_disabled", chat_id=chat_id, event_id=event_id
            )
            return

        try:
            await self.bot.send_message(chat_id=chat_id, text=message, parse_mode=None)
            await logger.ainfo(
                "telegram_message_sent", chat_id=chat_id, event_id=event_id
            )
        except TelegramError as e:
            await logger.aerror(
                "telegram_message_failed", chat_id=chat_id, error=str(e)
            )
            raise DeliveryProviderError(f"Failed to send Telegram message: {e}") from e

    async def send_event_message(self, chat_id: str, event: Event) -> None:
        message = Formatter.format_message(event)
        await self.send_message(chat_id, message, event.id)
