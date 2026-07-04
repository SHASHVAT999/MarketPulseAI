import json

import structlog
from pydantic import ValidationError

from app.services.ai.schemas.reasoning_schema import ReasoningOutputSchema

logger = structlog.get_logger(__name__)


class ResponseValidator:
    """Validates raw text output from LLMs against Pydantic schemas."""

    @staticmethod
    def validate_narrative(raw_text: str) -> ReasoningOutputSchema | None:
        """Parses and validates a JSON string into a ReasoningOutputSchema."""
        # LLMs often wrap JSON in markdown block. Strip it if present.
        clean_text = raw_text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        elif clean_text.startswith("```"):
            clean_text = clean_text[3:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]

        clean_text = clean_text.strip()

        try:
            data = json.loads(clean_text)
            return ReasoningOutputSchema(**data)
        except json.JSONDecodeError as e:
            logger.error("json_decode_error", error=str(e), text=raw_text[:200])
            return None
        except ValidationError as e:
            logger.error("pydantic_validation_error", error=str(e), text=raw_text[:200])
            return None
