"""Невеликі структурні контракти для експорту й сповіщення (ISP)."""

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from student_manager.lab04.models import ExperimentResult


@runtime_checkable
class Exporter(Protocol):
    def export(self, results: Sequence[ExperimentResult]) -> str: ...


class Notifier(Protocol):
    def send(self, text: str) -> None: ...
