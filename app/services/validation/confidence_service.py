import math


class ConfidenceService:
    """Calculates confidence scores based on statistical validity."""

    @staticmethod
    def calculate_historical_support(
        sample_size: int,
        average_return: float,
        p_value: float,
        positive_ratio: float,
    ) -> float:
        """Calculate confidence for historical relationship performance."""
        if sample_size < 5:
            return 0.1  # Too little data to be confident

        # Sample size factor (asymptotic to 1 as size -> 50)
        size_factor = (
            min(1.0, math.log10(sample_size) / math.log10(50)) if sample_size > 0 else 0
        )

        # P-value factor (1 if < 0.01, drops off towards 0)
        p_factor = 1.0
        if p_value > 0.01:
            p_factor = max(0.0, 1.0 - (p_value - 0.01) * 10.0)

        # Effect size factor (using % returns, so 1.0 = 1%)
        effect_factor = min(1.0, abs(average_return) / 2.0)

        # Consistency factor (how often the direction is the same)
        consistency_factor = max(positive_ratio, 1.0 - positive_ratio)

        # Weighted combination
        score = (
            (size_factor * 0.3)
            + (p_factor * 0.3)
            + (effect_factor * 0.2)
            + (consistency_factor * 0.2)
        )
        return min(1.0, max(0.0, score))

    @staticmethod
    def combine_scores(rule_confidence: float, historical_support: float) -> float:
        """Combine the deterministic rule confidence with the historical support."""
        # Weighted average, giving slightly more weight to historical empirical data
        return (rule_confidence * 0.4) + (historical_support * 0.6)
