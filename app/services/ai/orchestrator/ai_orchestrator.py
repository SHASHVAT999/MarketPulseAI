"""AI Orchestrator — manages provider selection, failover, validation, and caching.

Enriches deterministically-processed events with AI reasoning.
AI outputs are always secondary to deterministic intelligence.
"""

import time
from typing import Any, Dict

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import get_settings
from app.models.reasoning import ReasoningOutput, ReasoningRun
from app.services.ai.cache.response_cache import ResponseCache
from app.services.ai.context_builder import ContextBuilder
from app.services.ai.prompts import get_master_prompt_template
from app.services.ai.providers.gemini_provider import GeminiProvider
from app.services.ai.providers.groq_provider import GroqProvider
from app.services.ai.providers.mock_provider import MockProvider
from app.services.ai.schemas.reasoning_schema import ReasoningOutputSchema
from app.services.ai.scoring.reasoning_score import ReasoningScorer
from app.services.ai.validators.hallucination_validator import HallucinationValidator
from app.services.ai.validators.response_validator import ResponseValidator

logger = structlog.get_logger(__name__)


class AIOrchestrator:
    """Manages AI provider selection, fallback logic, validation, and caching."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.providers = {
            "groq": GroqProvider(),
            "gemini": GeminiProvider(),
            "mock": MockProvider(),
        }
        self.settings = get_settings()
        self.order = [p.strip() for p in self.settings.AI_PROVIDER_ORDER.split(",")]

    async def enrich_event(
        self, event_id: int, deterministic_data: Dict[str, Any]
    ) -> ReasoningOutputSchema | None:
        """Enrich a deterministically processed event with AI reasoning."""
        if not self.settings.ENABLE_REASONING:
            return None

        # 1. Check cache
        cache_key = f"reasoning_{event_id}_v1"
        if self.settings.ENABLE_AI_CACHE:
            cached = ResponseCache.get(cache_key)
            if cached:
                await logger.ainfo("ai_cache_hit", event_id=event_id)
                return cached

        # 2. Build prompt context
        context_builder = ContextBuilder(self.session)
        context = await context_builder.build_context(event_id, deterministic_data)
        if not context:
            await logger.awarning("event_not_found_for_ai", event_id=event_id)
            return None

        prompt = get_master_prompt_template().render(**context)

        # 3. Provider cascade loop
        for provider_name in self.order:
            provider = self.providers.get(provider_name)
            if not provider:
                continue

            if provider_name == "groq" and not self.settings.ENABLE_GROQ:
                continue
            if provider_name == "gemini" and not self.settings.ENABLE_GEMINI:
                continue

            await logger.ainfo(
                "attempting_ai_provider", provider=provider_name, event_id=event_id
            )

            # Retry loop per provider
            for attempt in range(self.settings.MAX_REASONING_RETRIES):
                start_time = time.time()
                raw_text, tokens = await provider.generate_reasoning(prompt)
                latency = time.time() - start_time

                status = "success"
                output: ReasoningOutputSchema | None = None

                if raw_text:
                    output = ResponseValidator.validate_narrative(raw_text)
                    if output:
                        if self.settings.ENABLE_HALLUCINATION_CHECKS:
                            validation_result = (
                                HallucinationValidator.validate_detailed(
                                    output, context
                                )
                            )
                            if not validation_result.is_valid:
                                failures = ",".join(validation_result.failures[:3])
                                status = f"hallucination:{failures}"
                                output = None
                    else:
                        status = "validation_failed"
                else:
                    status = "generation_failed"

                # Persist the run log
                run = ReasoningRun(
                    event_id=event_id,
                    provider=provider_name,
                    model=provider_name,
                    prompt_version="2.0",
                    latency_ms=latency * 1000,
                    status=status,
                )
                self.session.add(run)

                if output:
                    # Score the output
                    scores = ReasoningScorer.score(output, context)

                    # Persist the final output with scores in payload
                    output_payload = output.model_dump(mode="json")
                    output_payload["quality_scores"] = scores

                    ai_out = ReasoningOutput(
                        event_id=event_id,
                        summary=output.summary,
                        market_interpretation=output.market_interpretation,
                        second_order_effects=[
                            s.model_dump() for s in output.second_order_effects
                        ],
                        historical_analogues=[
                            h.model_dump() for h in output.historical_analogues
                        ],
                        risks=[r.model_dump() for r in output.risks],
                        opportunities=[o.model_dump() for o in output.opportunities],
                        alternative_scenarios={
                            "bull_case": output.bull_case.model_dump(),
                            "bear_case": output.bear_case.model_dump(),
                            "base_case": output.base_case.model_dump(),
                        },
                        uncertainties=output.uncertainties,
                        confidence_adjustment=output.confidence_adjustment,
                        reasoning_text=output.reasoning,
                        payload=output_payload,
                    )
                    self.session.add(ai_out)
                    await self.session.commit()

                    # Cache successful output
                    if self.settings.ENABLE_AI_CACHE:
                        ResponseCache.set(cache_key, output)

                    await logger.ainfo(
                        "ai_reasoning_complete",
                        event_id=event_id,
                        provider=provider_name,
                        overall_score=scores.get("overall_score"),
                        latency_ms=round(latency * 1000, 1),
                    )
                    return output

                await logger.awarning(
                    "ai_attempt_failed",
                    provider=provider_name,
                    attempt=attempt + 1,
                    status=status,
                )

        # If we fall through the provider loop, all failed
        await self.session.commit()
        await logger.aerror("all_ai_providers_failed", event_id=event_id)
        return None
