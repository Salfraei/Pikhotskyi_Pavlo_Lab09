"""Структуровані дані наукового експерименту."""
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class Experiment:
    experiment_id: int
    name: str
    researcher: str
    parameter: str
    result: float
    date: date


@dataclass(slots=True)
class ValidationCounts:
    total: int = 0
    valid: int = 0
    invalid: int = 0
