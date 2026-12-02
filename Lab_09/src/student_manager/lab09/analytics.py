"""Pure-Python baseline, NumPy vectorization and large test data."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from math import sqrt
import math
from random import Random

import numpy as np

from .models import ExperimentResult


def generate_results(count: int, seed: int = 15) -> list[float]:
    """Deterministic numerical results for stress benchmarks."""
    if count < 0:
        raise ValueError("count cannot be negative")
    rng = Random(seed)
    return [rng.uniform(-5.0, 105.0) for _ in range(count)]


def statistics_python(values: Sequence[float]) -> dict[str, float]:
    """Baseline statistics, population standard deviation, two Python passes."""
    if not values:
        return {"count": 0, "average": 0.0, "minimum": 0.0, "maximum": 0.0, "std": 0.0}
    total = 0.0
    minimum = float("inf")
    maximum = float("-inf")
    for value in values:
        total += value
        if value < minimum:
            minimum = value
        if value > maximum:
            maximum = value
    mean = total / len(values)
    squared = 0.0
    for value in values:
        squared += (value - mean) ** 2
    return {"count": len(values), "average": mean, "minimum": minimum,
            "maximum": maximum, "std": sqrt(squared / len(values))}


def statistics_numpy(values: Sequence[float]) -> dict[str, float]:
    array = np.asarray(values, dtype=np.float64)
    if array.size == 0:
        return {"count": 0, "average": 0.0, "minimum": 0.0, "maximum": 0.0, "std": 0.0}
    return {"count": int(array.size), "average": float(array.mean()),
            "minimum": float(array.min()), "maximum": float(array.max()), "std": float(array.std())}


def range_filter_python(values: Sequence[float], minimum: float, maximum: float) -> list[float]:
    if minimum > maximum:
        raise ValueError("Invalid range")
    return [value for value in values if minimum <= value <= maximum]


def range_filter_numpy(values: Sequence[float], minimum: float, maximum: float) -> list[float]:
    if minimum > maximum:
        raise ValueError("Invalid range")
    arr = np.asarray(values, dtype=np.float64)
    return arr[(arr >= minimum) & (arr <= maximum)].tolist()


def researcher_statistics(records: Iterable[ExperimentResult]) -> dict[str, dict[str, float]]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for row in records:
        grouped[row.researcher].append(row.result)
    return {researcher: statistics_python(vals) for researcher, vals in grouped.items()}


def expensive_score(value: float, iterations: int = 60) -> float:
    """Intentionally CPU-bound pure-Python score to study the GIL."""
    if iterations < 0:
        raise ValueError("iterations cannot be negative")
    for _ in range(iterations):
        value = math.sin(value) ** 2 + math.cos(value) ** 2 + math.sqrt(abs(value) + 1.0)
    return value


def score_sequential(values: Sequence[float], iterations: int = 60) -> list[float]:
    return [expensive_score(x, iterations) for x in values]
