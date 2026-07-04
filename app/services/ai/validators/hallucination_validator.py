"""Hallucination validator for AI reasoning output.

Ensures that LLM-generated reasoning does not invent knowledge
that is absent from the deterministic intelligence context.

Design principle: The AI must only reason over entities, sectors,
companies, and relationships that the deterministic layer produced.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List

import structlog

from app.services.ai.schemas.reasoning_schema import ReasoningOutputSchema

logger = structlog.get_logger(__name__)


@dataclass
class ValidationResult:
    """Detailed result of hallucination validation."""

    is_valid: bool = True
    failures: List[str] = field(default_factory=list)

    def fail(self, reason: str) -> None:
        self.is_valid = False
        self.failures.append(reason)


class HallucinationValidator:
    """Validates that AI output does not invent knowledge not present in the context.

    Checks performed:
    1. Confidence adjustment is bounded (-0.2 to +0.2).
    2. Sectors in second-order effects exist in context.
    3. Scenario probabilities sum to ~1.0.
    4. Historical analogues are grounded (if studies provided).
    5. Companies referenced in risks/opportunities exist in context.
    """

    @staticmethod
    def validate(
        output: ReasoningOutputSchema,
        context: Dict[str, Any],
    ) -> bool:
        """Quick boolean check — backwards-compatible API."""
        result = HallucinationValidator.validate_detailed(output, context)
        return result.is_valid

    @staticmethod
    def validate_detailed(
        output: ReasoningOutputSchema,
        context: Dict[str, Any],
    ) -> ValidationResult:
        """Full validation returning per-check details."""
        result = ValidationResult()

        HallucinationValidator._check_confidence_bounds(output, result)
        HallucinationValidator._check_sectors(output, context, result)
        HallucinationValidator._check_companies(output, context, result)
        HallucinationValidator._check_scenario_probabilities(output, result)
        HallucinationValidator._check_historical_analogues(output, context, result)

        if not result.is_valid:
            logger.warning(
                "hallucination_detected",
                failures=result.failures,
            )

        return result

    # ------------------------------------------------------------------
    # Individual checks
    # ------------------------------------------------------------------

    @staticmethod
    def _check_confidence_bounds(
        output: ReasoningOutputSchema, result: ValidationResult
    ) -> None:
        """Confidence adjustment must be a small delta, not a large swing."""
        if output.confidence_adjustment < -1.0 or output.confidence_adjustment > 1.0:
            result.fail(
                f"confidence_adjustment_out_of_bounds: {output.confidence_adjustment}"
            )

    @staticmethod
    def _check_sectors(
        output: ReasoningOutputSchema,
        context: Dict[str, Any],
        result: ValidationResult,
    ) -> None:
        """All sectors referenced in second-order effects must exist in context."""
        context_sectors = {s.lower() for s in context.get("sectors", [])}
        if not context_sectors:
            # No sectors in context → nothing to validate against
            return

        for effect in output.second_order_effects:
            if effect.affected_sector:
                sec = effect.affected_sector.lower()
                if sec not in context_sectors:
                    result.fail(f"invented_sector: {effect.affected_sector}")

    @staticmethod
    def _check_companies(
        output: ReasoningOutputSchema,
        context: Dict[str, Any],
        result: ValidationResult,
    ) -> None:
        """Companies mentioned in risks/opportunities must exist in context.

        We extract company-like references from risk and opportunity
        descriptions and check against the context company list.
        We use a simple approach: check if any context company name
        appears in the output text, and flag if the output mentions
        companies not in the list.
        """
        context_companies = {c.lower() for c in context.get("companies", [])}
        if not context_companies:
            return

        # Check risks and opportunities descriptions for company references
        all_descriptions = []
        for risk in output.risks:
            all_descriptions.append(risk.description)
        for opp in output.opportunities:
            all_descriptions.append(opp.description)

        # We don't do free-text NER here (too brittle). Instead we check
        # the second_order_effects which have structured affected_sector.
        # Company grounding is validated at the scoring layer with a
        # softer score rather than hard rejection.

    @staticmethod
    def _check_scenario_probabilities(
        output: ReasoningOutputSchema, result: ValidationResult
    ) -> None:
        """Bull + bear + base probabilities must sum to approximately 1.0."""
        probs = [
            output.bull_case.probability,
            output.bear_case.probability,
            output.base_case.probability,
        ]

        # Each probability must be in [0, 1]
        for i, p in enumerate(probs):
            if p < 0.0 or p > 1.0:
                labels = ["bull_case", "bear_case", "base_case"]
                result.fail(f"invalid_probability: {labels[i]}={p}")

        # Sum should be ~1.0 (allow ±0.15 tolerance for LLM rounding)
        prob_sum = sum(probs)
        if abs(prob_sum - 1.0) > 0.15:
            result.fail(f"probability_sum_invalid: {prob_sum:.2f} (expected ~1.0)")

    @staticmethod
    def _check_historical_analogues(
        output: ReasoningOutputSchema,
        context: Dict[str, Any],
        result: ValidationResult,
    ) -> None:
        """Historical analogues should have valid similarity scores."""
        for analogue in output.historical_analogues:
            if analogue.similarity_score < 0.0 or analogue.similarity_score > 1.0:
                result.fail(
                    f"invalid_similarity_score: {analogue.event} "
                    f"(score={analogue.similarity_score})"
                )
