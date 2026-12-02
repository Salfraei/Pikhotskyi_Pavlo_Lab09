"""Validated domain objects and version-aware statistics cache."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
import math
from typing import Iterable


@dataclass(frozen=True, slots=True)
class Researcher:
    researcher_id: int
    name: str

    def __post_init__(self) -> None:
        if self.researcher_id <= 0 or not self.name.strip():
            raise ValueError("Researcher needs a positive ID and a name")


@dataclass(frozen=True, slots=True)
class ExperimentResult:
    experiment_id: int
    name: str
    researcher: str
    parameter: str
    result: float
    date: date

    def __post_init__(self) -> None:
        if self.experiment_id <= 0:
            raise ValueError("Experiment ID must be positive")
        if not self.name.strip() or not self.researcher.strip() or not self.parameter.strip():
            raise ValueError("Name, researcher and parameter must not be empty")
        if not math.isfinite(self.result):
            raise ValueError("Experiment result must be finite")
        if not isinstance(self.date, date):
            raise ValueError("Date must be a datetime.date")


class ExperimentSeries:
    """Mutable series; cache is invalidated after every change."""

    def __init__(self, records: Iterable[ExperimentResult] = ()) -> None:
        self._records: dict[int, ExperimentResult] = {}
        self._version = 0
        self._cache: dict[str | None, tuple[int, dict[str, float]]] = {}
        self.cache_hits = 0
        self.cache_misses = 0
        for record in records:
            self.add(record)

    @property
    def version(self) -> int:
        return self._version

    def __len__(self) -> int:
        return len(self._records)

    def add(self, result: ExperimentResult) -> None:
        if result.experiment_id in self._records:
            raise ValueError("Duplicate experiment ID")
        self._records[result.experiment_id] = result
        self._invalidate()

    def update_result(self, experiment_id: int, value: float) -> None:
        old = self._records[experiment_id]
        self._records[experiment_id] = replace(old, result=value)
        self._invalidate()

    def _invalidate(self) -> None:
        self._version += 1
        self._cache.clear()

    def find_by_researcher(self, name: str) -> list[ExperimentResult]:
        return [row for row in self._records.values() if row.researcher.casefold() == name.casefold()]

    def filter_by_range(self, minimum: float, maximum: float) -> list[ExperimentResult]:
        if minimum > maximum:
            raise ValueError("Minimum must not exceed maximum")
        return [row for row in self._records.values() if minimum <= row.result <= maximum]

    def ordered_by_date(self) -> list[ExperimentResult]:
        return sorted(self._records.values(), key=lambda row: (row.date, row.experiment_id))

    def statistics(self, researcher: str | None = None) -> dict[str, float]:
        key = researcher.casefold() if researcher is not None else None
        cached = self._cache.get(key)
        if cached is not None and cached[0] == self._version:
            self.cache_hits += 1
            return dict(cached[1])
        self.cache_misses += 1
        from .analytics import statistics_python
        selected = self._records.values() if key is None else self.find_by_researcher(researcher or "")
        values = [row.result for row in selected]
        computed = statistics_python(values)
        self._cache[key] = (self._version, computed)
        return dict(computed)
