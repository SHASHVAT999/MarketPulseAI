from typing import Optional, Tuple

import structlog
from groq import AsyncGroq

from app.core.config.settings import get_settings
from app.services.ai.providers.base_provider import BaseProvider

logger = structlog.get_logger(__name__)


class GroqProvider(BaseProvider):
    """Groq API integration for low-latency reasoning."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = (
            AsyncGroq(api_key=self.settings.GROQ_API_KEY)
            if self.settings.GROQ_API_KEY
            else None
        )
        # Use a high-capability model available on Groq
        self.model = "llama3-70b-8192"

    @property
    def name(self) -> str:
        return "groq"

    async def generate_reasoning(
        self, prompt: str
    ) -> Tuple[Optional[str], Optional[int]]:
        if not self.client:
            logger.error("groq_client_not_configured")
            return None, None

        try:
            response = await self.client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a precise JSON-generating system. Return "
                            "exactly what is requested, and nothing else."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                model=self.model,
                temperature=0.2,
                response_format={"type": "json_object"},
                max_tokens=2048,
                timeout=self.settings.AI_TIMEOUT,
            )
            content = response.choices[0].message.content
            tokens = response.usage.total_tokens if response.usage else 0
            return content, tokens
        except Exception as e:
            logger.error("groq_generation_failed", error=str(e))
            return None, None
