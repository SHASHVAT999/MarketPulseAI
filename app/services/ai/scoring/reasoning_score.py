"""Quality scoring for AI reasoning output.

Computes five sub-scores and an overall aggregate:

- grounding_score:    Are referenced sectors/companies from the context?
- consistency_score:  Are scenario probabilities valid and bounded?
- completeness_score: How many output fields were meaningfully filled?
- citation_score:     Are historical analogues backed by event studies?
- schema_score:       Did the output parse successfully? (always 1.0 if we reach here)
"""

from typing import Any, Dict

from app.services.ai.schemas.reasoning_schema import ReasoningOutputSchema

# Weights for the aggregate score
_WEIGHTS = {
    "grounding_score": 0.30,
    "consistency_score": 0.20,
    "completeness_score": 0.20,
    "citation_score": 0.15,
    "schema_score": 0.15,
}


class ReasoningScorer:
    """Calculates quality scores for AI reasoning output."""

    @staticmethod
    def score(
        output: ReasoningOutputSchema, context: Dict[str, Any]
    ) -> Dict[str, float]:
        scores: Dict[str, float] = {
            "grounding_score": ReasoningScorer._grounding(output, context),
            "consistency_score": ReasoningScorer._consistency(output),
            "completeness_score": ReasoningScorer._completeness(output),
            "citation_score": ReasoningScorer._citation(output, context),
            "schema_score": 1.0,  # If Pydantic parsed it, schema is valid
        }

        # Weighted aggregate
        overall = sum(scores[k] * _WEIGHTS[k] for k in _WEIGHTS)
        scores["overall_score"] = round(overall, 4)

        return scores

    # ------------------------------------------------------------------
    # Sub-scorers
    # ------------------------------------------------------------------

    @staticmethod
    def _grounding(output: ReasoningOutputSchema, context: Dict[str, Any]) -> float:
        """Check that referenced sectors AND companies come from context."""
        sector_score = ReasoningScorer._entity_overlap(
            mentioned={
                e.affected_sector.lower()
                for e in output.second_order_effects
                if e.affected_sector
            },
            context_set={s.lower() for s in context.get("sectors", [])},
        )

        # Extract company mentions from risks + opportunities text
        # (simple substring check against known company names)
        context_companies = {c.lower() for c in context.get("companies", [])}
        if not context_companies:
            company_score = 1.0  # No companies in context → nothing to ground
        else:
            risk_opp_text = " ".join(
                [r.description for r in output.risks]
                + [o.description for o in output.opportunities]
            ).lower()

            # Count how many context companies are mentioned
            mentioned_count = sum(1 for c in context_companies if c in risk_opp_text)
            # Score = fraction of context companies referenced (higher = more grounded)
            # If output doesn't mention any companies, that's fine (score 1.0)
            if risk_opp_text.strip():
                company_score = max(mentioned_count / len(context_companies), 0.5)
            else:
                company_score = 1.0

        return round((sector_score + company_score) / 2, 4)

    @staticmethod
    def _consistency(output: ReasoningOutputSchema) -> float:
        """Validate scenario probabilities and confidence adjustment."""
        score = 1.0

        probs = [
            output.bull_case.probability,
            output.bear_case.probability,
            output.base_case.probability,
        ]

        # All probabilities in [0, 1]
        if not all(0.0 <= p <= 1.0 for p in probs):
            score -= 0.5

        # Sum should be ~1.0
        if abs(sum(probs) - 1.0) >= 0.1:
            score -= 0.3

        # Confidence adjustment should be small
        if abs(output.confidence_adjustment) > 0.5:
            score -= 0.2

        return max(round(score, 4), 0.0)

    @staticmethod
    def _completeness(output: ReasoningOutputSchema) -> float:
        """Fraction of expected fields that are meaningfully filled."""
        checks = [
            bool(output.summary),
            bool(output.market_interpretation),
            bool(output.second_order_effects),
            bool(output.historical_analogues),
            bool(output.risks),
            bool(output.opportunities),
            bool(output.bull_case and output.bear_case and output.base_case),
            bool(output.uncertainties),
            bool(output.reasoning),
        ]
        return round(sum(checks) / len(checks), 4)

    @staticmethod
    def _citation(output: ReasoningOutputSchema, context: Dict[str, Any]) -> float:
        """Check if historical analogues reference actual studies from context."""
        if not output.historical_analogues:
            return 0.0

        historical_studies = context.get("historical_studies", [])
        if not historical_studies:
            # Studies not provided — give partial credit for having analogues
            return 0.5

        # Check if any analogue text overlaps with study descriptions
        study_text = " ".join(str(s) for s in historical_studies).lower()
        grounded_count = 0
        for analogue in output.historical_analogues:
            # Simple heuristic: check if keywords from the analogue appear in studies
            analogue_words = set(analogue.event.lower().split())
            study_words = set(study_text.split())
            overlap = analogue_words.intersection(study_words)
            if len(overlap) >= 2:  # At least 2 shared keywords
                grounded_count += 1

        if grounded_count > 0:
            return round(grounded_count / len(output.historical_analogues), 4)

        # Analogues exist but none match studies — partial credit
        return 0.3

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _entity_overlap(mentioned: set, context_set: set) -> float:
        """Compute overlap score between mentioned and context entities."""
        if not mentioned:
            return 1.0  # Nothing mentioned → nothing hallucinated
        if not context_set:
            return 0.0  # Mentioned items but no context → can't verify
        overlap = mentioned.intersection(context_set)
        return round(len(overlap) / len(mentioned), 4)
