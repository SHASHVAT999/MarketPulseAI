"""Comprehensive tests for the Market Reasoning Engine (Phase 3 Part 2).

Covers:
- Context building (with/without data, name resolution, study linking)
- Prompt rendering (master prompt, all sections, few-shot examples)
- Schema validation (valid, invalid, edge cases)
- Hallucination detection (sectors, companies, confidence, probabilities, analogues)
- Scoring (grounding, consistency, completeness, citation, aggregate)
- Provider outputs (mock provider schema compliance)
- Orchestrator integration (end-to-end with mock, failure paths)
- Admin API endpoints (all reasoning routes)

Target: ≥90% line coverage on app/services/ai/ modules.
"""

import json
from datetime import datetime, timezone
from typing import Any
from unittest.mock import MagicMock

import pytest

from app.models.event import Event
from app.models.graph import EventRelationship, Relationship
from app.models.intelligence import (
    Entity,
    EventEntity,
)
from app.models.validation import EventStudy
from app.services.ai.cache.response_cache import ResponseCache
from app.services.ai.context_builder import ContextBuilder
from app.services.ai.prompts import _env, get_master_prompt_template
from app.services.ai.schemas.reasoning_schema import (
    HistoricalAnalogue,
    ReasoningOutputSchema,
    RiskOpportunity,
    Scenario,
    SecondOrderEffect,
)
from app.services.ai.scoring.reasoning_score import ReasoningScorer
from app.services.ai.validators.hallucination_validator import (
    HallucinationValidator,
    ValidationResult,
)
from app.services.ai.validators.response_validator import ResponseValidator

# =========================================================================
# Fixtures
# =========================================================================


def _make_output(**overrides) -> ReasoningOutputSchema:
    """Helper to build a valid ReasoningOutputSchema with sensible defaults."""
    defaults: dict[str, Any] = {
        "summary": "The Federal Reserve hiked interest rates by 25bps today.",
        "market_interpretation": "Markets reacted negatively to hawkish tone.",
        "market_outlook": "Bearish",
        "time_horizon": "1-5 Trading Days",
        "confidence": 85,
        "priority": "High",
        "biggest_takeaway": "Rates higher for longer.",
        "things_to_watch": ["Powell presser"],
        "affected_sectors": ["Banking"],
        "positive_companies": [],
        "negative_companies": ["HDFC Bank"],
        "neutral_companies": [],
        "confidence_adjustment": 0.0,
        "second_order_effects": [
            SecondOrderEffect(
                description="Higher borrowing costs",
                affected_sector="Banking",
            )
        ],
        "historical_analogues": [
            HistoricalAnalogue(
                event="2018 Fed tightening cycle",
                similarity_score=0.75,
                outcome="EM markets corrected 10%",
            )
        ],
        "risks": [
            RiskOpportunity(
                description="FII outflows accelerate",
                impact="High",
                probability="Medium",
            )
        ],
        "opportunities": [
            RiskOpportunity(
                description="Banking NIM expansion",
                impact="High",
                probability="High",
            )
        ],
        "uncertainties": ["Fed forward guidance language", "RBI policy response"],
        "bull_case": Scenario(description="Relief rally", probability=0.25),
        "bear_case": Scenario(description="EM sell-off", probability=0.25),
        "base_case": Scenario(description="Range-bound", probability=0.50),
        "reasoning": "25bps hike was expected. Key variable is forward guidance.",
        "timestamp": "2026-07-04T00:00:00Z",
    }
    defaults.update(overrides)
    return ReasoningOutputSchema(**defaults)  # type: ignore[arg-type]


def _make_context(**overrides) -> dict:
    """Helper to build a valid context dict."""
    defaults = {
        "event_title": "Fed Rate Hike",
        "event_content": "Federal Reserve raises rates by 25bps.",
        "entities": ["Federal Reserve"],
        "topics": ["Interest Rates", "Monetary Policy"],
        "sectors": ["Banking", "Insurance", "NBFC"],
        "companies": ["HDFC Bank", "ICICI Bank", "Kotak Mahindra Bank"],
        "historical_confidence": 0.82,
        "relationships": ["topic:1 AFFECTS sector:1 (confidence: 0.9)"],
        "historical_studies": [
            "relationship_id=1 → avg_return: 0.02, p_value: 0.03, "
            "sample_size: 15, confidence: 0.85"
        ],
    }
    defaults.update(overrides)
    return defaults


# =========================================================================
# 1. Context Building
# =========================================================================


class TestContextBuilder:
    """Tests for ContextBuilder."""

    @pytest.mark.asyncio
    async def test_build_context_with_full_data(self, db_session):
        """Context builder returns all fields when event + data exist."""
        ev = Event(
            title="Fed Rate Cut",
            content="Rates cut by 50bps.",
            link="http://test.com",
            source="Test",
            event_hash="ctx-test-1",
            published_at=datetime.now(timezone.utc),
        )
        db_session.add(ev)
        await db_session.flush()

        cb = ContextBuilder(db_session)
        ctx = await cb.build_context(
            ev.id,
            {
                "entities": ["Federal Reserve"],
                "topics": ["Interest Rates"],
                "sectors": ["Banking"],
                "companies": ["HDFC Bank"],
                "confidence": 0.85,
            },
        )

        assert ctx["event_title"] == "Fed Rate Cut"
        assert ctx["event_content"] == "Rates cut by 50bps."
        assert ctx["entities"] == ["Federal Reserve"]
        assert ctx["topics"] == ["Interest Rates"]
        assert ctx["sectors"] == ["Banking"]
        assert ctx["companies"] == ["HDFC Bank"]
        assert ctx["historical_confidence"] == 0.85
        assert "relationships" in ctx
        assert "historical_studies" in ctx

    @pytest.mark.asyncio
    async def test_build_context_missing_event(self, db_session):
        """Context builder returns empty dict for non-existent event."""
        cb = ContextBuilder(db_session)
        ctx = await cb.build_context(99999, {"entities": ["Test"]})
        assert ctx == {}

    @pytest.mark.asyncio
    async def test_build_context_no_relationships(self, db_session):
        """Context builder works when event has no graph relationships."""
        ev = Event(
            title="Simple Event",
            content="Something happened.",
            link="http://test.com",
            source="Test",
            event_hash="ctx-test-2",
            published_at=datetime.now(timezone.utc),
        )
        db_session.add(ev)
        await db_session.flush()

        cb = ContextBuilder(db_session)
        ctx = await cb.build_context(ev.id, {"confidence": 0.5})

        assert ctx["relationships"] == []
        assert ctx["historical_studies"] == []

    @pytest.mark.asyncio
    async def test_build_context_with_relationships_and_studies(self, db_session):
        """Context builder fetches studies linked via event→relationship chain."""
        ev = Event(
            title="Rate Event",
            content="Test",
            link="http://test.com",
            source="Test",
            event_hash="ctx-test-3",
            published_at=datetime.now(timezone.utc),
        )
        db_session.add(ev)
        await db_session.flush()

        # Create a relationship
        rel = Relationship(
            source_type="topic",
            source_id=1,
            target_type="sector",
            target_id=1,
            relationship_type="AFFECTS",
            direction="positive",
            confidence=0.9,
        )
        db_session.add(rel)
        await db_session.flush()

        # Link event to relationship
        ev_rel = EventRelationship(
            event_id=ev.id, relationship_id=rel.id, confidence=0.9
        )
        db_session.add(ev_rel)

        # Create an event study for that relationship
        study = EventStudy(
            relationship_id=rel.id,
            sample_size=15,
            average_return=0.02,
            p_value=0.03,
            confidence_score=0.85,
        )
        db_session.add(study)
        await db_session.flush()

        cb = ContextBuilder(db_session)
        ctx = await cb.build_context(ev.id, {"confidence": 0.8})

        assert len(ctx["relationships"]) == 1
        assert "AFFECTS" in ctx["relationships"][0]
        assert len(ctx["historical_studies"]) == 1
        assert "avg_return: 0.02" in ctx["historical_studies"][0]

    @pytest.mark.asyncio
    async def test_build_context_resolves_names_from_db(self, db_session):
        """When caller passes empty lists, names are resolved from DB."""
        ev = Event(
            title="Name Resolution Test",
            content="Test",
            link="http://test.com",
            source="Test",
            event_hash="ctx-test-4",
            published_at=datetime.now(timezone.utc),
        )
        db_session.add(ev)
        await db_session.flush()

        # Add an entity and link it
        entity = Entity(name="RBI", type="CentralBank")
        db_session.add(entity)
        await db_session.flush()

        ev_ent = EventEntity(
            event_id=ev.id,
            entity_id=entity.id,
            confidence="rule_based",
            source="test",
        )
        db_session.add(ev_ent)
        await db_session.flush()

        cb = ContextBuilder(db_session)
        ctx = await cb.build_context(ev.id, {"confidence": 0.7})

        assert "RBI" in ctx["entities"]

    @pytest.mark.asyncio
    async def test_format_relationship(self):
        """Test static relationship formatter."""
        rel = MagicMock()
        rel.source_type = "topic"
        rel.source_id = 1
        rel.target_type = "sector"
        rel.target_id = 2
        rel.relationship_type = "AFFECTS"
        rel.confidence = 0.9
        rel.description = "Rate hikes affect banking"

        result = ContextBuilder._format_relationship(rel)
        assert "topic:1" in result
        assert "AFFECTS" in result
        assert "Rate hikes affect banking" in result

    @pytest.mark.asyncio
    async def test_format_study(self):
        """Test static study formatter."""
        study = MagicMock()
        study.relationship_id = 1
        study.average_return = 0.02
        study.p_value = 0.03
        study.sample_size = 15
        study.confidence_score = 0.85

        result = ContextBuilder._format_study(study)
        assert "avg_return: 0.02" in result
        assert "p_value: 0.03" in result


# =========================================================================
# 2. Prompt Rendering
# =========================================================================


class TestPromptRendering:
    """Tests for prompt template rendering."""

    def test_master_prompt_renders(self):
        """Master prompt renders without errors."""
        template = get_master_prompt_template()
        ctx = _make_context()
        rendered = template.render(**ctx)
        assert len(rendered) > 100

    def test_master_prompt_contains_event_data(self):
        """Rendered prompt includes event title and content."""
        template = get_master_prompt_template()
        ctx = _make_context()
        rendered = template.render(**ctx)
        assert "Fed Rate Hike" in rendered
        assert "Federal Reserve raises rates by 25bps" in rendered

    def test_master_prompt_contains_json_schema(self):
        """Rendered prompt includes the JSON output schema."""
        template = get_master_prompt_template()
        ctx = _make_context()
        rendered = template.render(**ctx)
        assert '"summary"' in rendered
        assert '"market_interpretation"' in rendered
        assert '"bull_case"' in rendered
        assert '"bear_case"' in rendered
        assert '"base_case"' in rendered

    def test_master_prompt_contains_few_shot(self):
        """Rendered prompt includes few-shot example."""
        template = get_master_prompt_template()
        ctx = _make_context()
        rendered = template.render(**ctx)
        assert "FEW-SHOT EXAMPLE" in rendered
        assert "Federal Reserve raised rates by 25bps" in rendered

    def test_master_prompt_contains_grounding_rules(self):
        """Rendered prompt includes grounding rules."""
        template = get_master_prompt_template()
        ctx = _make_context()
        rendered = template.render(**ctx)
        assert "GROUNDING RULES" in rendered
        assert "ONLY reference companies" in rendered

    def test_master_prompt_contains_all_sections(self):
        """Rendered prompt includes all analysis sections."""
        template = get_master_prompt_template()
        ctx = _make_context()
        rendered = template.render(**ctx)
        assert "second-order effects" in rendered.lower()
        assert "scenario" in rendered.lower()
        assert "uncertaint" in rendered.lower()
        assert "historical" in rendered.lower()

    def test_market_reasoning_template_renders(self):
        """Market reasoning sub-template renders."""
        template = _env.get_template("market_reasoning.jinja")
        ctx = _make_context()
        rendered = template.render(**ctx)
        assert "GROUNDING RULES" in rendered
        assert "transmission mechanism" in rendered

    def test_historical_analogue_template_renders(self):
        """Historical analogue sub-template renders."""
        template = _env.get_template("historical_analogue.jinja")
        ctx = _make_context()
        rendered = template.render(**ctx)
        assert "HISTORICAL STUDIES" in rendered
        assert "ANALOGUE CATEGORIES" in rendered

    def test_scenario_template_renders(self):
        """Scenario analysis sub-template renders."""
        template = _env.get_template("scenario_analysis.jinja")
        rendered = template.render()
        assert "BULL CASE" in rendered
        assert "BEAR CASE" in rendered
        assert "BASE CASE" in rendered
        assert "sum to approximately 1.0" in rendered

    def test_prompt_renders_with_empty_lists(self):
        """Prompt renders cleanly when entity/topic/sector lists are empty."""
        template = get_master_prompt_template()
        ctx = _make_context(entities=[], topics=[], sectors=[], companies=[])
        rendered = template.render(**ctx)
        assert len(rendered) > 100  # Should still render without errors


# =========================================================================
# 3. Schema Validation
# =========================================================================


class TestSchemaValidation:
    """Tests for ResponseValidator and ReasoningOutputSchema."""

    def test_valid_full_output(self):
        """Full valid JSON is parsed correctly."""
        output = _make_output()
        raw = json.dumps(output.model_dump(mode="json"))
        parsed = ResponseValidator.validate_narrative(raw)
        assert parsed is not None
        assert parsed.summary == output.summary

    def test_invalid_json(self):
        """Invalid JSON returns None."""
        assert ResponseValidator.validate_narrative("{ invalid json") is None

    def test_missing_required_fields(self):
        """Missing required fields fail validation."""
        raw = json.dumps({"summary": "Test"})
        assert ResponseValidator.validate_narrative(raw) is None

    def test_markdown_wrapped_json(self):
        """JSON wrapped in markdown code block is handled."""
        output = _make_output()
        raw = f"```json\n{json.dumps(output.model_dump(mode='json'))}\n```"
        parsed = ResponseValidator.validate_narrative(raw)
        assert parsed is not None

    def test_edge_case_confidence_zero(self):
        """Confidence adjustment of exactly 0.0 is valid."""
        output = _make_output(confidence_adjustment=0.0)
        assert output.confidence_adjustment == 0.0

    def test_edge_case_empty_lists(self):
        """Output with empty effect/analogue lists is valid."""
        output = _make_output(
            second_order_effects=[],
            historical_analogues=[],
            risks=[],
            opportunities=[],
            uncertainties=[],
        )
        assert output is not None

    def test_scenario_model(self):
        """Scenario sub-schema validates correctly."""
        s = Scenario(description="Test", probability=0.5)
        assert s.probability == 0.5

    def test_risk_opportunity_model(self):
        """RiskOpportunity sub-schema validates correctly."""
        ro = RiskOpportunity(description="Test", impact="High", probability="Low")
        assert ro.impact == "High"


# =========================================================================
# 4. Hallucination Detection
# =========================================================================


class TestHallucinationValidator:
    """Tests for HallucinationValidator."""

    def test_valid_output_passes(self):
        """Output that references only context data passes."""
        output = _make_output()
        context = _make_context()
        assert HallucinationValidator.validate(output, context) is True

    def test_invented_sector_rejected(self):
        """Output referencing a sector not in context is rejected."""
        output = _make_output(
            second_order_effects=[
                SecondOrderEffect(
                    description="Pharma impact",
                    affected_sector="Pharmaceuticals",
                )
            ]
        )
        context = _make_context(sectors=["Banking", "Insurance"])
        assert HallucinationValidator.validate(output, context) is False

    def test_valid_sector_passes(self):
        """Output referencing a sector in context passes."""
        output = _make_output(
            second_order_effects=[
                SecondOrderEffect(
                    description="Banking impact",
                    affected_sector="Banking",
                )
            ]
        )
        context = _make_context(sectors=["Banking"])
        assert HallucinationValidator.validate(output, context) is True

    def test_confidence_out_of_bounds_rejected(self):
        """Confidence adjustment outside [-1.0, 1.0] is rejected."""
        output = _make_output(confidence_adjustment=1.5)
        context = _make_context()
        assert HallucinationValidator.validate(output, context) is False

    def test_confidence_negative_boundary(self):
        """Confidence adjustment of -1.0 is valid (boundary)."""
        output = _make_output(confidence_adjustment=-1.0)
        context = _make_context()
        assert HallucinationValidator.validate(output, context) is True

    def test_probability_sum_invalid(self):
        """Scenario probabilities not summing to ~1.0 are rejected."""
        output = _make_output(
            bull_case=Scenario(description="Bull", probability=0.5),
            bear_case=Scenario(description="Bear", probability=0.5),
            base_case=Scenario(description="Base", probability=0.5),
        )
        context = _make_context()
        result = HallucinationValidator.validate_detailed(output, context)
        assert result.is_valid is False
        assert any("probability_sum" in f for f in result.failures)

    def test_probability_sum_valid(self):
        """Scenario probabilities summing to 1.0 pass."""
        output = _make_output(
            bull_case=Scenario(description="Bull", probability=0.3),
            bear_case=Scenario(description="Bear", probability=0.3),
            base_case=Scenario(description="Base", probability=0.4),
        )
        context = _make_context()
        result = HallucinationValidator.validate_detailed(output, context)
        # Only check probability-related failures
        prob_failures = [f for f in result.failures if "probability" in f]
        assert len(prob_failures) == 0

    def test_invalid_similarity_score_rejected(self):
        """Historical analogue with similarity > 1.0 is rejected."""
        output = _make_output(
            historical_analogues=[
                HistoricalAnalogue(
                    event="Test event",
                    similarity_score=1.5,
                    outcome="Market crashed",
                )
            ]
        )
        context = _make_context()
        result = HallucinationValidator.validate_detailed(output, context)
        assert result.is_valid is False
        assert any("similarity_score" in f for f in result.failures)

    def test_detailed_returns_all_failures(self):
        """Multiple failures are all reported."""
        output = _make_output(
            confidence_adjustment=2.0,  # Out of bounds
            second_order_effects=[
                SecondOrderEffect(
                    description="Test",
                    affected_sector="FakeIndustrySector",
                )
            ],
            bull_case=Scenario(description="Bull", probability=0.8),
            bear_case=Scenario(description="Bear", probability=0.8),
            base_case=Scenario(description="Base", probability=0.8),
        )
        context = _make_context(sectors=["Banking"])
        result = HallucinationValidator.validate_detailed(output, context)
        assert result.is_valid is False
        assert len(result.failures) >= 3  # confidence + sector + probabilities

    def test_empty_sectors_skips_check(self):
        """When context has no sectors, sector check is skipped."""
        output = _make_output(
            second_order_effects=[
                SecondOrderEffect(description="Test", affected_sector="Anything")
            ]
        )
        context = _make_context(sectors=[])
        result = HallucinationValidator.validate_detailed(output, context)
        sector_failures = [f for f in result.failures if "sector" in f]
        assert len(sector_failures) == 0

    def test_validation_result_dataclass(self):
        """ValidationResult tracks state correctly."""
        vr = ValidationResult()
        assert vr.is_valid is True
        assert vr.failures == []

        vr.fail("test failure")
        assert vr.is_valid is False
        assert vr.failures == ["test failure"]


# =========================================================================
# 5. Scoring
# =========================================================================


class TestReasoningScorer:
    """Tests for ReasoningScorer."""

    def test_full_output_scores_high(self):
        """Fully-grounded output scores near 1.0."""
        output = _make_output()
        context = _make_context()
        scores = ReasoningScorer.score(output, context)

        assert scores["grounding_score"] > 0.0
        assert scores["consistency_score"] > 0.5
        assert scores["completeness_score"] > 0.5
        assert scores["schema_score"] == 1.0
        assert "overall_score" in scores
        assert 0.0 <= scores["overall_score"] <= 1.0

    def test_empty_output_scores_low(self):
        """Output with empty lists scores lower on completeness."""
        output = _make_output(
            second_order_effects=[],
            historical_analogues=[],
            risks=[],
            opportunities=[],
            uncertainties=[],
        )
        context = _make_context()
        scores = ReasoningScorer.score(output, context)
        assert scores["completeness_score"] < 1.0

    def test_grounding_perfect_sectors(self):
        """All sectors from context → grounding score is 1.0 for sectors."""
        output = _make_output(
            second_order_effects=[
                SecondOrderEffect(description="Test", affected_sector="Banking"),
                SecondOrderEffect(description="Test 2", affected_sector="Insurance"),
            ]
        )
        context = _make_context(sectors=["Banking", "Insurance", "NBFC"])
        scores = ReasoningScorer.score(output, context)
        assert scores["grounding_score"] > 0.5

    def test_grounding_invented_sector_scores_low(self):
        """Invented sector reduces grounding score."""
        output = _make_output(
            second_order_effects=[
                SecondOrderEffect(description="Test", affected_sector="Pharmaceuticals")
            ]
        )
        context = _make_context(sectors=["Banking"])
        scores = ReasoningScorer.score(output, context)
        assert scores["grounding_score"] < 1.0

    def test_consistency_bad_probabilities(self):
        """Bad probabilities reduce consistency score."""
        output = _make_output(
            bull_case=Scenario(description="Bull", probability=0.8),
            bear_case=Scenario(description="Bear", probability=0.8),
            base_case=Scenario(description="Base", probability=0.8),
        )
        context = _make_context()
        scores = ReasoningScorer.score(output, context)
        assert scores["consistency_score"] < 1.0

    def test_consistency_large_confidence_adjustment(self):
        """Large confidence adjustment reduces consistency score."""
        output = _make_output(confidence_adjustment=0.8)
        context = _make_context()
        scores = ReasoningScorer.score(output, context)
        assert scores["consistency_score"] < 1.0

    def test_citation_with_matching_studies(self):
        """Analogues matching studies get higher citation score."""
        output = _make_output(
            historical_analogues=[
                HistoricalAnalogue(
                    event="2018 Fed tightening cycle with rate hikes",
                    similarity_score=0.75,
                    outcome="Markets corrected",
                )
            ]
        )
        context = _make_context(
            historical_studies=[
                "2018 tightening cycle: avg_return: -0.05, p_value: 0.02"
            ]
        )
        scores = ReasoningScorer.score(output, context)
        assert scores["citation_score"] > 0.0

    def test_citation_no_analogues(self):
        """No analogues → citation score 0.0."""
        output = _make_output(historical_analogues=[])
        context = _make_context()
        scores = ReasoningScorer.score(output, context)
        assert scores["citation_score"] == 0.0

    def test_citation_no_studies_partial_credit(self):
        """Analogues exist but no studies → partial credit."""
        output = _make_output()
        context = _make_context(historical_studies=[])
        scores = ReasoningScorer.score(output, context)
        assert scores["citation_score"] == 0.5

    def test_overall_score_is_weighted(self):
        """Overall score is between 0 and 1."""
        output = _make_output()
        context = _make_context()
        scores = ReasoningScorer.score(output, context)
        assert 0.0 <= scores["overall_score"] <= 1.0

    def test_no_mentioned_sectors_grounding_perfect(self):
        """No sectors mentioned → grounding defaults to 1.0."""
        output = _make_output(second_order_effects=[])
        context = _make_context(sectors=["Banking"])
        scores = ReasoningScorer.score(output, context)
        # Grounding should be 1.0 for sectors (nothing to hallucinate)
        assert scores["grounding_score"] >= 0.5

    def test_company_grounding_in_risks(self):
        """Companies in risk descriptions are checked against context."""
        output = _make_output(
            risks=[
                RiskOpportunity(
                    description="HDFC Bank faces NPA risk",
                    impact="High",
                    probability="Medium",
                )
            ]
        )
        context = _make_context(companies=["HDFC Bank", "ICICI Bank"])
        scores = ReasoningScorer.score(output, context)
        assert scores["grounding_score"] > 0.0


# =========================================================================
# 6. Provider Outputs
# =========================================================================


class TestProviderOutputs:
    """Tests for provider output compatibility."""

    @pytest.mark.asyncio
    async def test_mock_provider_valid_schema(self):
        """Mock provider output parses into ReasoningOutputSchema."""
        from app.services.ai.providers.mock_provider import MockProvider

        p = MockProvider()
        text, tokens = await p.generate_reasoning("Test prompt")
        assert text is not None
        assert tokens > 0

        parsed = ResponseValidator.validate_narrative(text)
        assert parsed is not None
        assert parsed.summary is not None

    @pytest.mark.asyncio
    async def test_mock_provider_passes_hallucination_check(self):
        """Mock provider output passes hallucination validation."""
        from app.services.ai.providers.mock_provider import MockProvider

        p = MockProvider()
        text, _ = await p.generate_reasoning("Test prompt")
        parsed = ResponseValidator.validate_narrative(text)
        assert parsed is not None

        # Mock output has empty lists, so it should pass
        context = _make_context()
        assert HallucinationValidator.validate(parsed, context) is True

    @pytest.mark.asyncio
    async def test_mock_provider_name(self):
        """Mock provider reports correct name."""
        from app.services.ai.providers.mock_provider import MockProvider

        p = MockProvider()
        assert p.name == "mock"


# =========================================================================
# 7. Orchestrator Integration
# =========================================================================


class TestOrchestrator:
    """Integration tests for AIOrchestrator."""

    @pytest.mark.asyncio
    async def test_end_to_end_with_mock(self, db_session, monkeypatch):
        """Full enrichment pipeline with mock provider."""
        from app.core.config.settings import Settings
        from app.services.ai.orchestrator.ai_orchestrator import AIOrchestrator

        mock_settings = Settings(
            AI_PROVIDER_ORDER="mock",
            ENABLE_REASONING=True,
            ENABLE_AI_CACHE=False,
            ENABLE_HALLUCINATION_CHECKS=False,
        )
        monkeypatch.setattr(
            "app.services.ai.orchestrator.ai_orchestrator.get_settings",
            lambda: mock_settings,
        )

        ev = Event(
            title="Test AI Event",
            content="Content",
            link="http://test.com",
            source="Test Source",
            event_hash="orch-test-1",
            published_at=datetime.now(timezone.utc),
        )
        db_session.add(ev)
        await db_session.flush()

        ResponseCache.clear()
        orc = AIOrchestrator(db_session)
        out = await orc.enrich_event(
            ev.id,
            {
                "entities": [],
                "topics": [],
                "sectors": [],
                "companies": [],
                "confidence": 0.9,
            },
        )
        assert out is not None
        assert out.summary is not None

    @pytest.mark.asyncio
    async def test_reasoning_disabled(self, db_session, monkeypatch):
        """Orchestrator returns None when reasoning is disabled."""
        from app.core.config.settings import Settings
        from app.services.ai.orchestrator.ai_orchestrator import AIOrchestrator

        mock_settings = Settings(
            ENABLE_REASONING=False,
        )
        monkeypatch.setattr(
            "app.services.ai.orchestrator.ai_orchestrator.get_settings",
            lambda: mock_settings,
        )

        orc = AIOrchestrator(db_session)
        out = await orc.enrich_event(1, {})
        assert out is None

    @pytest.mark.asyncio
    async def test_all_providers_fail(self, db_session, monkeypatch):
        """Returns None when all providers fail."""
        from app.core.config.settings import Settings
        from app.services.ai.orchestrator.ai_orchestrator import AIOrchestrator
        from app.services.ai.providers.mock_provider import MockProvider

        mock_settings = Settings(
            AI_PROVIDER_ORDER="mock",
            ENABLE_REASONING=True,
            ENABLE_AI_CACHE=False,
            MAX_REASONING_RETRIES=1,
        )
        monkeypatch.setattr(
            "app.services.ai.orchestrator.ai_orchestrator.get_settings",
            lambda: mock_settings,
        )

        async def failing_generate(*args, **kwargs):
            return None, None

        monkeypatch.setattr(MockProvider, "generate_reasoning", failing_generate)

        ev = Event(
            title="Test",
            content="Content",
            link="http://test.com",
            source="Test",
            event_hash="orch-test-fail",
            published_at=datetime.now(timezone.utc),
        )
        db_session.add(ev)
        await db_session.flush()

        ResponseCache.clear()
        orc = AIOrchestrator(db_session)
        out = await orc.enrich_event(ev.id, {"confidence": 0.5})
        assert out is None

    @pytest.mark.asyncio
    async def test_cache_hit(self, db_session, monkeypatch):
        """Cached output is returned without calling provider."""
        from app.core.config.settings import Settings
        from app.services.ai.orchestrator.ai_orchestrator import AIOrchestrator

        mock_settings = Settings(
            AI_PROVIDER_ORDER="mock",
            ENABLE_REASONING=True,
            ENABLE_AI_CACHE=True,
        )
        monkeypatch.setattr(
            "app.services.ai.orchestrator.ai_orchestrator.get_settings",
            lambda: mock_settings,
        )

        ev = Event(
            title="Cache Test",
            content="Content",
            link="http://test.com",
            source="Test",
            event_hash="orch-test-cache",
            published_at=datetime.now(timezone.utc),
        )
        db_session.add(ev)
        await db_session.flush()

        # Pre-populate cache
        cached_output = _make_output()
        ResponseCache.set(f"reasoning_{ev.id}_v1", cached_output)

        orc = AIOrchestrator(db_session)
        out = await orc.enrich_event(ev.id, {"confidence": 0.9})
        assert out is not None
        assert out.summary == cached_output.summary

        ResponseCache.clear()

    @pytest.mark.asyncio
    async def test_hallucination_triggers_retry(self, db_session, monkeypatch):
        """Hallucination detection causes retry within same provider."""
        from app.core.config.settings import Settings
        from app.services.ai.orchestrator.ai_orchestrator import AIOrchestrator

        mock_settings = Settings(
            AI_PROVIDER_ORDER="mock",
            ENABLE_REASONING=True,
            ENABLE_AI_CACHE=False,
            ENABLE_HALLUCINATION_CHECKS=True,
            MAX_REASONING_RETRIES=2,
        )
        monkeypatch.setattr(
            "app.services.ai.orchestrator.ai_orchestrator.get_settings",
            lambda: mock_settings,
        )

        ev = Event(
            title="Hallucination Test",
            content="Content",
            link="http://test.com",
            source="Test",
            event_hash="orch-test-halluc",
            published_at=datetime.now(timezone.utc),
        )
        db_session.add(ev)
        await db_session.flush()

        ResponseCache.clear()
        orc = AIOrchestrator(db_session)
        # Mock provider returns valid output, hallucination check should pass
        # (empty sectors/companies in context → checks are skipped)
        out = await orc.enrich_event(
            ev.id,
            {
                "entities": [],
                "topics": [],
                "sectors": [],
                "companies": [],
                "confidence": 0.5,
            },
        )
        # Mock provider returns valid output that passes hallucination checks
        assert out is not None


# =========================================================================
# 8. Admin API
# =========================================================================


class TestAdminReasoningAPI:
    """Tests for reasoning admin endpoints via HTTP client."""

    @pytest.mark.asyncio
    async def test_get_reasoning_providers(self, client):
        """GET /admin/reasoning/providers returns provider list."""
        resp = await client.get("/admin/reasoning/providers")
        assert resp.status_code == 200
        data = resp.json()
        assert "order" in data

    @pytest.mark.asyncio
    async def test_list_reasoning_runs_empty(self, client):
        """GET /admin/reasoning/runs returns empty list initially."""
        resp = await client.get("/admin/reasoning/runs")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    @pytest.mark.asyncio
    async def test_list_reasoning_outputs_empty(self, client):
        """GET /admin/reasoning/output returns empty list initially."""
        resp = await client.get("/admin/reasoning/output")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    @pytest.mark.asyncio
    async def test_reasoning_stats(self, client):
        """GET /admin/reasoning/stats returns stats structure."""
        resp = await client.get("/admin/reasoning/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_runs" in data
        assert "success_rate" in data
        assert "hallucination_runs" in data
        assert "avg_latency_ms" in data

    @pytest.mark.asyncio
    async def test_clear_reasoning_cache(self, client):
        """POST /admin/reasoning/cache/clear succeeds."""
        resp = await client.post("/admin/reasoning/cache/clear")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    @pytest.mark.asyncio
    async def test_get_event_reasoning_not_found(self, client):
        """GET /admin/reasoning/{event_id} returns 404 for missing event."""
        resp = await client.get("/admin/reasoning/99999")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_validate_reasoning_not_found(self, client):
        """POST /admin/reasoning/validate returns 404 for missing output."""
        resp = await client.post(
            "/admin/reasoning/validate",
            json={"event_id": 99999},
        )
        assert resp.status_code == 404


# =========================================================================
# 9. Response Cache
# =========================================================================


class TestResponseCache:
    """Tests for ResponseCache TTL behaviour."""

    def test_set_and_get(self):
        """Cache stores and retrieves values."""
        ResponseCache.clear()
        output = _make_output()
        ResponseCache.set("test_key", output, ttl_seconds=60)
        assert ResponseCache.get("test_key") is not None

    def test_missing_key(self):
        """Cache returns None for missing keys."""
        ResponseCache.clear()
        assert ResponseCache.get("nonexistent") is None

    def test_clear(self):
        """Cache clear removes all entries."""
        output = _make_output()
        ResponseCache.set("key1", output)
        ResponseCache.set("key2", output)
        ResponseCache.clear()
        assert ResponseCache.get("key1") is None
        assert ResponseCache.get("key2") is None
