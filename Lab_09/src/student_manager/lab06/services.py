"""Репозиторій та сервіс аналізу для перевірки через Mock/fake."""
from __future__ import annotations
from collections.abc import Iterable
from typing import Protocol
from .exceptions import RepositoryError
from .models import ExperimentResult, ExperimentSeries

class Repository(Protocol):
    def add(self, result: ExperimentResult) -> None: ...
    def all(self) -> list[ExperimentResult]: ...

class Reporter(Protocol):
    def publish(self, summary: dict[str, float | int | None]) -> str: ...

class ExperimentRepository:
    def __init__(self) -> None:
        self._items: dict[int, ExperimentResult] = {}
    def add(self, result: ExperimentResult) -> None:
        key = result.experiment.experiment_id
        if key in self._items:
            raise RepositoryError("Повторний experiment_id")
        self._items[key] = result
    def get(self, key: int) -> ExperimentResult | None:
        return self._items.get(key)
    def all(self) -> list[ExperimentResult]:
        return list(self._items.values())

class ExperimentService:
    def __init__(self, repository: Repository, reporter: Reporter) -> None:
        self.repository = repository
        self.reporter = reporter
    def add_many(self, records: Iterable[ExperimentResult]) -> int:
        total = 0
        for record in records:
            self.repository.add(record)
            total += 1
        return total
    def summarize(self) -> dict[str, float | int | None]:
        series = ExperimentSeries(self.repository.all())
        return {"count": len(series), "average": series.average(),
                "minimum": series.minimum(), "maximum": series.maximum()}
    def statistics_by_parameter(self) -> dict[str, dict[str, float | int | None]]:
        """Порівнює тільки вимірювання з однаковим параметром та одиницею."""
        groups: dict[str, ExperimentSeries] = {}
        for record in self.repository.all():
            key = f"{record.measurement.parameter} [{record.measurement.unit}]"
            groups.setdefault(key, ExperimentSeries()).add(record)
        return {key: {"count": len(series), "average": series.average(),
                      "minimum": series.minimum(), "maximum": series.maximum()}
                for key, series in sorted(groups.items())}

    def publish(self) -> str:
        summary = self.summarize()
        return self.reporter.publish(summary)

class TextReporter:
    def publish(self, summary: dict[str, float | int | None]) -> str:
        return f"Records: {summary['count']}; average: {summary['average']}"
