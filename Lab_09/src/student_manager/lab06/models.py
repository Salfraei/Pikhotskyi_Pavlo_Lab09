"""Типізовані об'єкти експерименту та агрегат серії."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from math import isfinite
from collections.abc import Iterator
from .exceptions import ValidationError

@dataclass(frozen=True, slots=True)
class Researcher:
    name: str
    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValidationError("Дослідник обов'язковий", field="researcher")

@dataclass(frozen=True, slots=True)
class Experiment:
    experiment_id: int
    name: str
    researcher: Researcher
    def __post_init__(self) -> None:
        if self.experiment_id <= 0:
            raise ValidationError("ID має бути додатним", field="experiment_id")
        if not self.name.strip():
            raise ValidationError("Назва обов'язкова", field="name")

@dataclass(frozen=True, slots=True)
class Measurement:
    parameter: str
    value: float
    unit: str
    recorded_on: date
    def __post_init__(self) -> None:
        if not self.parameter.strip():
            raise ValidationError("Параметр обов'язковий", field="parameter")
        if not self.unit.strip():
            raise ValidationError("Одиниця вимірювання обов'язкова", field="unit")
        if not isfinite(self.value):
            raise ValidationError("Значення має бути скінченним", field="value")
        if not isinstance(self.recorded_on, date):
            raise ValidationError("Дата повинна мати тип date", field="date")

@dataclass(frozen=True, slots=True)
class ExperimentResult:
    experiment: Experiment
    measurement: Measurement
    def to_dict(self) -> dict[str, int | str | float]:
        return {"experiment_id": self.experiment.experiment_id,
                "name": self.experiment.name,
                "researcher": self.experiment.researcher.name,
                "parameter": self.measurement.parameter,
                "value": self.measurement.value,
                "unit": self.measurement.unit,
                "date": self.measurement.recorded_on.isoformat()}

@dataclass(slots=True)
class ExperimentSeries:
    items: list[ExperimentResult] = field(default_factory=list)
    def add(self, result: ExperimentResult) -> None:
        self.items.append(result)
    def __len__(self) -> int:
        return len(self.items)
    def __iter__(self) -> Iterator[ExperimentResult]:
        return iter(self.items)
    def average(self) -> float | None:
        return sum(item.measurement.value for item in self.items) / len(self) if self.items else None
    def minimum(self) -> float | None:
        return min((item.measurement.value for item in self.items), default=None)
    def maximum(self) -> float | None:
        return max((item.measurement.value for item in self.items), default=None)
    def by_researcher(self, name: str) -> list[ExperimentResult]:
        return [item for item in self.items if item.experiment.researcher.name.casefold() == name.casefold()]
    def in_range(self, minimum: float, maximum: float) -> list[ExperimentResult]:
        if minimum > maximum:
            raise ValueError("minimum > maximum")
        return [item for item in self.items if minimum <= item.measurement.value <= maximum]
