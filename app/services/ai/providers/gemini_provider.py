from typing import Any, Optional, Tuple

import google.generativeai as genai
import structlog

from app.core.config.settings import get_settings
from app.services.ai.providers.base_provider import BaseProvider

logger = structlog.get_logger(__name__)


class GeminiProvider(BaseProvider):
    """Google Gemini API integration."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.model: Any = None
        if self.settings.GEMINI_API_KEY:
            genai.configure(api_key=self.settings.GEMINI_API_KEY)
            self.model = genai.GenerativeModel(
                "gemini-1.5-flash",
                generation_config={
                    "response_mime_type": "application/json",
                    "temperature": 0.2,
                },
            )

    @property
    def name(self) -> str:
        return "gemini"

    async def generate_reasoning(
        self, prompt: str
    ) -> Tuple[Optional[str], Optional[int]]:
        if not self.model:
            logger.error("gemini_client_not_configured")
            return None, None

        try:
            response = await self.model.generate_content_async(prompt)
            content = response.text
            tokens = (
                response.usage_metadata.total_token_count
                if hasattr(response, "usage_metadata")
                else 0
            )
            return content, tokens
        except Exception as e:
            logger.error("gemini_generation_failed", error=str(e))
            return None, None
