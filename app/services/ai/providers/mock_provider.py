import json
from datetime import datetime, timezone
from typing import Optional, Tuple

from app.services.ai.providers.base_provider import BaseProvider


class MockProvider(BaseProvider):
    """Fallback provider that returns deterministic structured output for testing."""

    def __init__(self) -> None:
        pass

    @property
    def name(self) -> str:
        return "mock"

    async def generate_reasoning(
        self, prompt: str
    ) -> Tuple[Optional[str], Optional[int]]:
        payload = {
            "summary": "This is a mock summary generated deterministically.",
            "market_interpretation": "The market views this event as a mild positive.",
            "confidence_adjustment": 0.0,
            "second_order_effects": [],
            "historical_analogues": [],
            "risks": [],
            "opportunities": [],
            "uncertainties": [],
            "bull_case": {"description": "Bull", "probability": 0.3},
            "bear_case": {"description": "Bear", "probability": 0.3},
            "base_case": {"description": "Base", "probability": 0.4},
            "reasoning": "Since this is the mock provider, reasoning is hardcoded.",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        return json.dumps(payload), 50
