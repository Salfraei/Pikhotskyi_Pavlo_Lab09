"""Сутності предметної області «Наукові експерименти» (варіант №15)."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date

from student_manager.lab04.value_objects import MeasurementValue


@dataclass(frozen=True, slots=True)
class Researcher:
    """Дослідник: незмінна перевірена предметна сутність."""

    id: int
    name: str

    def __post_init__(self) -> None:
        if self.id <= 0 or not self.name.strip():
            raise ValueError("Некоректні дані дослідника")


@dataclass(frozen=True, slots=True)
class Measurement:
    """Одне вимірювання, пов'язане з ідентифікатором експерименту."""

    experiment_id: int
    parameter: str
    value: MeasurementValue
    recorded_on: date

    def __post_init__(self) -> None:
        if self.experiment_id <= 0 or not self.parameter.strip():
            raise ValueError("Некоректні дані вимірювання")


@dataclass(frozen=True, slots=True)
class ExperimentResult:
    """DTO агрегованих значень для звіту й CSV-експорту."""

    experiment_id: int
    name: str
    researcher: str
    count: int
    average: float | None
    minimum: float | None
    maximum: float | None

    @property
    def has_measurements(self) -> bool:
        return self.count > 0


class Experiment:
    """Експеримент володіє списком вимірювань (композиція)."""

    def __init__(self, id: int, name: str, researcher: Researcher) -> None:
        if id <= 0 or not name.strip():
            raise ValueError("Некоректний експеримент")
        self._id = id
        self._name = name.strip()
        self._researcher = researcher
        self._measurements: list[Measurement] = []

    @property
    def id(self) -> int:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def researcher(self) -> Researcher:
        return self._researcher

    def rename(self, name: str) -> None:
        if not name.strip():
            raise ValueError("Назва не може бути порожньою")
        self._name = name.strip()

    def add_measurement(self, measurement: Measurement) -> None:
        if measurement.experiment_id != self._id:
            raise ValueError("Вимірювання належить іншому експерименту")
        self._measurements.append(measurement)

    def __len__(self) -> int:
        return len(self._measurements)

    def __iter__(self) -> Iterator[Measurement]:
        return iter(self._measurements)

    def __contains__(self, parameter: object) -> bool:
        return isinstance(parameter, str) and any(
            measurement.parameter == parameter
            for measurement in self._measurements
        )

    def __str__(self) -> str:
        return f"{self._name} (#{self._id}, {len(self)} вимірювань)"


class ExperimentSeries(Experiment):
    """Спеціалізований експеримент із кодом серії (is-a Experiment)."""

    def __init__(
        self,
        id: int,
        name: str,
        researcher: Researcher,
        series_code: str,
    ) -> None:
        super().__init__(id, name, researcher)
        if not series_code.strip():
            raise ValueError("Потрібний код серії")
        self.series_code = series_code.strip()

    def __str__(self) -> str:
        return f"{super().__str__()} [серія {self.series_code}]"
