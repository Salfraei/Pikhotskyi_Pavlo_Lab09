"""Замінні інфраструктурні реалізації експорту й сповіщення."""

from __future__ import annotations

import csv
from collections.abc import Sequence
from io import StringIO

from student_manager.lab04.models import ExperimentResult


class CsvExporter:
    def export(self, results: Sequence[ExperimentResult]) -> str:
        buffer = StringIO(newline="")
        writer = csv.writer(buffer)
        writer.writerow(
            ["experiment_id", "name", "researcher", "count", "average",
             "minimum", "maximum"]
        )
        for result in results:
            values = [result.average, result.minimum, result.maximum]
            writer.writerow(
                [result.experiment_id, result.name, result.researcher,
                 result.count, *("" if value is None else f"{value:.3f}"
                                 for value in values)]
            )
        return buffer.getvalue()


class ConsoleNotifier:
    def send(self, text: str) -> None:
        print(f"[Сповіщення] {text}")
