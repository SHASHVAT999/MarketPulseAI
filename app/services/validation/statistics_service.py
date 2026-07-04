import math
from typing import Sequence


class StatisticsService:
    """Provides pure mathematical functions for validation."""

    @staticmethod
    def average(data: Sequence[float]) -> float:
        if not data:
            return 0.0
        return sum(data) / len(data)

    @staticmethod
    def median(data: Sequence[float]) -> float:
        if not data:
            return 0.0
        sorted_data = sorted(data)
        n = len(sorted_data)
        mid = n // 2
        if n % 2 == 0:
            return (sorted_data[mid - 1] + sorted_data[mid]) / 2.0
        else:
            return sorted_data[mid]

    @staticmethod
    def variance(data: Sequence[float], sample: bool = True) -> float:
        if not data or (sample and len(data) < 2):
            return 0.0
        avg = StatisticsService.average(data)
        sq_diffs = [(x - avg) ** 2 for x in data]
        divisor = len(data) - 1 if sample else len(data)
        return sum(sq_diffs) / divisor

    @staticmethod
    def std_dev(data: Sequence[float], sample: bool = True) -> float:
        var = StatisticsService.variance(data, sample)
        return math.sqrt(var)

    @staticmethod
    def z_score(value: float, mean: float, std_dev: float) -> float:
        if std_dev == 0.0:
            return 0.0
        return (value - mean) / std_dev

    @staticmethod
    def p_value_from_z(z: float) -> float:
        """Approximates a two-tailed p-value from a z-score."""
        return math.erfc(abs(z) / math.sqrt(2.0))

    @staticmethod
    def t_stat_one_sample(data: Sequence[float], pop_mean: float = 0.0) -> float:
        n = len(data)
        if n < 2:
            return 0.0
        mean = StatisticsService.average(data)
        s = StatisticsService.std_dev(data)
        if s == 0.0:
            return 0.0
        return (mean - pop_mean) / (s / math.sqrt(n))

    @staticmethod
    def p_value_one_sample(data: Sequence[float], pop_mean: float = 0.0) -> float:
        """Calculates approximate p-value for the sample mean vs pop_mean."""
        n = len(data)
        if n < 2:
            return 1.0
        t = StatisticsService.t_stat_one_sample(data, pop_mean)
        return StatisticsService.p_value_from_z(t)
