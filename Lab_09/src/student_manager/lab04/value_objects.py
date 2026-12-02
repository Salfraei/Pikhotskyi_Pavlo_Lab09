"""Валідовані незмінні об'єкти-значення для вимірювань."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class MeasurementValue:
    amount: float
    unit: str

    def __post_init__(self) -> None:
        if not isfinite(self.amount):
            raise ValueError("Значення вимірювання повинно бути скінченним")
        if not self.unit.strip():
            raise ValueError("Одиниця вимірювання обов'язкова")

    def __str__(self) -> str:
        return f"{self.amount:.2f} {self.unit}"


@dataclass(frozen=True, slots=True)
class ResultRange:
    minimum: float
    maximum: float

    def __post_init__(self) -> None:
        if not (isfinite(self.minimum) and isfinite(self.maximum)):
            raise ValueError("Межі повинні бути скінченними")
        if self.minimum > self.maximum:
            raise ValueError("Нижня межа перевищує верхню")

    def __contains__(self, value: object) -> bool:
        return isinstance(value, (int, float)) and (
            self.minimum <= value <= self.maximum
        )
