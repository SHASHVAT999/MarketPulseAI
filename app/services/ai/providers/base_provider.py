from abc import ABC, abstractmethod
from typing import Optional, Tuple


class BaseProvider(ABC):
    """Abstract base class for all AI LLM providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the provider (e.g., 'groq', 'gemini')."""
        pass

    @abstractmethod
    async def generate_reasoning(
        self, prompt: str
    ) -> Tuple[Optional[str], Optional[int]]:
        """
        Generates reasoning from the given prompt.

        Returns:
            A tuple of (raw_json_text, total_tokens_used).
            If the call fails, returns (None, None).
        """
        pass
