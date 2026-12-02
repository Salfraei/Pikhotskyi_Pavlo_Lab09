"""Validated value objects used by the service layer."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from math import isfinite


@dataclass(frozen=True, slots=True)
class ExperimentInput:
    name: str
    researcher: str
    parameter: str
    result: float
    date: date
    notes: str | None = None
    experiment_id: int | None = None

    def __post_init__(self) -> None:
        for field_name in ("name", "researcher", "parameter"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be nonempty")
        if isinstance(self.result, bool) or not isinstance(self.result, (int, float)):
            raise ValueError("result must be numeric")
        if not isfinite(float(self.result)) or abs(self.result) > 1e12:
            raise ValueError("result must be finite and within ±1e12")
        if not isinstance(self.date, date):
            raise ValueError("date must be a datetime.date")
        if self.experiment_id is not None and (
            not isinstance(self.experiment_id, int) or self.experiment_id <= 0
        ):
            raise ValueError("experiment_id must be a positive integer")
        if self.notes is not None and not isinstance(self.notes, str):
            raise ValueError("notes must be text or None")


@dataclass(frozen=True, slots=True)
class ResultStatistics:
    count: int
    average: float | None
    minimum: float | None
    maximum: float | None
