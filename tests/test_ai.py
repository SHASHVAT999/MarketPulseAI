import json
from datetime import datetime

import pytest

from app.models.event import Event
from app.services.ai.cache.response_cache import ResponseCache
from app.services.ai.orchestrator.ai_orchestrator import AIOrchestrator
from app.services.ai.providers.mock_provider import MockProvider
from app.services.ai.schemas.output_schemas import AINarrativeOutput
from app.services.ai.validators.response_validator import ResponseValidator


def test_cache():
    ResponseCache.clear()
    out = AINarrativeOutput(
        summary="Test",
        market_view="Test",
        confidence=0.8,
        impacted_sectors=[],
        impacted_companies=[],
        risks=[],
        opportunities=[],
        second_order_effects=[],
        alternative_scenarios=[],
        reasoning="Test",
        timestamp=datetime.now().isoformat(),
    )
    ResponseCache.set("test_key", out, ttl_seconds=60)

    assert ResponseCache.get("test_key") is not None
    assert ResponseCache.get("invalid_key") is None

    ResponseCache.clear()
    assert ResponseCache.get("test_key") is None


def test_validator():
    raw_good = """```json
    {
        "summary": "Sum", "market_interpretation": "View",
        "market_outlook": "Bullish", "time_horizon": "Intraday",
        "confidence": 80, "priority": "High",
        "biggest_takeaway": "Test takeaway", "things_to_watch": [],
        "affected_sectors": [], "positive_companies": [],
        "negative_companies": [], "neutral_companies": [],
        "confidence_adjustment": 0.05,
        "second_order_effects": [], "historical_analogues": [],
        "risks": [], "opportunities": [],
        "uncertainties": [],
        "bull_case": {"description": "Bull", "probability": 0.3},
        "bear_case": {"description": "Bear", "probability": 0.3},
        "base_case": {"description": "Base", "probability": 0.4},
        "reasoning": "Reason", "timestamp": "2023-01-01"
    }
    ```"""
    out = ResponseValidator.validate_narrative(raw_good)
    assert out is not None
    assert out.confidence_adjustment == 0.05

    raw_bad = "{ invalid json"
    assert ResponseValidator.validate_narrative(raw_bad) is None


@pytest.mark.asyncio
async def test_mock_provider():
    p = MockProvider()
    assert p.name == "mock"
    text, tokens = await p.generate_reasoning("Test prompt")
    assert tokens > 0
    assert text is not None

    out = ResponseValidator.validate_narrative(text)
    assert out is not None


@pytest.mark.asyncio
async def test_orchestrator(db_session, monkeypatch):
    from app.core.config.settings import Settings

    # Create a mock settings object
    mock_settings = Settings(AI_PROVIDER_ORDER="mock", ENABLE_AI=True)

    # We must patch get_settings everywhere
    monkeypatch.setattr(
        "app.services.ai.orchestrator.ai_orchestrator.get_settings",
        lambda: mock_settings,
    )

    # Needs an event
    ev = Event(
        title="Test AI Event",
        content="Content",
        link="http://test.com",
        source="Test Source",
        event_hash="test-hash-123",
        published_at=datetime.now(),
    )
    db_session.add(ev)
    await db_session.flush()

    orc = AIOrchestrator(db_session)
    payload = {
        "entities": [],
        "topics": [],
        "sectors": [],
        "companies": [],
        "confidence": 0.9,
    }

    out = await orc.enrich_event(ev.id, payload)
    assert out is not None
    assert out.confidence_adjustment == 0.0

    # Should be in cache
    assert ResponseCache.get(f"reasoning_{ev.id}_v1") is not None


@pytest.mark.asyncio
async def test_groq_provider(monkeypatch):
    from app.core.config.settings import Settings
    from app.services.ai.providers.groq_provider import GroqProvider

    monkeypatch.setattr(
        "app.services.ai.providers.groq_provider.get_settings",
        lambda: Settings(GROQ_API_KEY="test"),
    )

    class MockCompletions:
        @staticmethod
        async def create(*args, **kwargs):
            class Msg:
                content = json.dumps(
                    {
                        "summary": "ok",
                        "market_view": "ok",
                        "confidence": 0.5,
                        "impacted_sectors": [],
                        "impacted_companies": [],
                        "risks": [],
                        "opportunities": [],
                        "second_order_effects": [],
                        "alternative_scenarios": [],
                        "reasoning": "ok",
                        "timestamp": "now",
                    }
                )

            class Choice:
                message = Msg()

            class Usage:
                total_tokens = 100

            class Resp:
                choices = [Choice()]
                usage = Usage()

            return Resp()

    class MockChat:
        completions = MockCompletions

    class MockClient:
        chat = MockChat

    monkeypatch.setattr(
        "app.services.ai.providers.groq_provider.AsyncGroq",
        lambda api_key: MockClient(),
    )
    p = GroqProvider()
    res, tokens = await p.generate_reasoning("Test")
    assert tokens == 100
    assert "summary" in res


@pytest.mark.asyncio
async def test_gemini_provider(monkeypatch):
    from app.core.config.settings import Settings
    from app.services.ai.providers.gemini_provider import GeminiProvider

    monkeypatch.setattr(
        "app.services.ai.providers.gemini_provider.get_settings",
        lambda: Settings(GEMINI_API_KEY="test"),
    )

    class MockModel:
        async def generate_content_async(self, prompt):
            class Meta:
                total_token_count = 50

            class Resp:
                text = json.dumps(
                    {
                        "summary": "ok",
                        "market_view": "ok",
                        "confidence": 0.5,
                        "impacted_sectors": [],
                        "impacted_companies": [],
                        "risks": [],
                        "opportunities": [],
                        "second_order_effects": [],
                        "alternative_scenarios": [],
                        "reasoning": "ok",
                        "timestamp": "now",
                    }
                )
                usage_metadata = Meta()

            return Resp()

    monkeypatch.setattr("google.generativeai.configure", lambda api_key: None)
    monkeypatch.setattr(
        "google.generativeai.GenerativeModel", lambda *args, **kwargs: MockModel()
    )
    p = GeminiProvider()
    res, tokens = await p.generate_reasoning("test")
    assert tokens == 50


@pytest.mark.asyncio
async def test_orchestrator_failure(db_session, monkeypatch):
    from app.core.config.settings import Settings
    from app.services.ai.orchestrator.ai_orchestrator import AIOrchestrator
    from app.services.ai.providers.groq_provider import GroqProvider

    mock_settings = Settings(AI_PROVIDER_ORDER="groq", ENABLE_AI=True, MAX_AI_RETRIES=1)
    monkeypatch.setattr(
        "app.services.ai.orchestrator.ai_orchestrator.get_settings",
        lambda: mock_settings,
    )

    async def mock_generate(*args, **kwargs):
        return None, None

    monkeypatch.setattr(GroqProvider, "generate_reasoning", mock_generate)

    from app.services.ai.cache.response_cache import ResponseCache

    ResponseCache.clear()

    ev = Event(
        title="Test",
        content="Content",
        link="http://test.com",
        source="Test Source",
        event_hash="test-hash-fail",
        published_at=datetime.now(),
    )
    db_session.add(ev)
    await db_session.flush()

    orc = AIOrchestrator(db_session)
    out = await orc.enrich_event(ev.id, {})
    assert out is None


@pytest.mark.asyncio
async def test_provider_errors(monkeypatch):
    from app.core.config.settings import Settings
    from app.services.ai.providers.gemini_provider import GeminiProvider
    from app.services.ai.providers.groq_provider import GroqProvider

    # Test unconfigured
    monkeypatch.setattr(
        "app.services.ai.providers.groq_provider.get_settings",
        lambda: Settings(GROQ_API_KEY=""),
    )
    monkeypatch.setattr(
        "app.services.ai.providers.gemini_provider.get_settings",
        lambda: Settings(GEMINI_API_KEY=""),
    )

    g = GroqProvider()
    res, tok = await g.generate_reasoning("test")
    assert res is None

    gem = GeminiProvider()
    res, tok = await gem.generate_reasoning("test")
    assert res is None

    # Test exceptions
    monkeypatch.setattr(
        "app.services.ai.providers.groq_provider.get_settings",
        lambda: Settings(GROQ_API_KEY="test"),
    )
    monkeypatch.setattr(
        "app.services.ai.providers.gemini_provider.get_settings",
        lambda: Settings(GEMINI_API_KEY="test"),
    )

    class MockErrorCompletions:
        @staticmethod
        async def create(*args, **kwargs):
            raise ValueError("Error")

    class MockErrorChat:
        completions = MockErrorCompletions

    class MockClientErr:
        chat = MockErrorChat

    monkeypatch.setattr(
        "app.services.ai.providers.groq_provider.AsyncGroq",
        lambda api_key: MockClientErr(),
    )
    g = GroqProvider()
    res, tok = await g.generate_reasoning("test")
    assert res is None

    class MockModelErr:
        async def generate_content_async(self, prompt):
            raise ValueError("Error")

    monkeypatch.setattr("google.generativeai.configure", lambda api_key: None)
    monkeypatch.setattr(
        "google.generativeai.GenerativeModel", lambda *args, **kwargs: MockModelErr()
    )
    gem = GeminiProvider()
    res, tok = await gem.generate_reasoning("test")
    assert res is None
