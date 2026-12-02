"""Прикладний рівень: сервіс залежить від абстракцій, а не реалізацій."""

from __future__ import annotations

from collections.abc import Sequence

from student_manager.lab04.analytics import AnalysisStrategy
from student_manager.lab04.models import (
    Experiment, ExperimentResult, Measurement,
)
from student_manager.lab04.protocols import Exporter, Notifier
from student_manager.lab04.repositories import Repository
from student_manager.lab04.value_objects import ResultRange


class ExperimentService:
    def __init__(
        self,
        repository: Repository[Experiment],
        analysis: AnalysisStrategy,
        exporter: Exporter,
        notifier: Notifier,
    ) -> None:
        self._repository = repository
        self._analysis = analysis
        self._exporter = exporter
        self._notifier = notifier

    def register(self, experiment: Experiment) -> None:
        self._repository.add(experiment)
        self._notifier.send(f"Зареєстровано: {experiment.name}")

    def add_result(self, experiment_id: int, measurement: Measurement) -> None:
        experiment = self._repository.get(experiment_id)
        if experiment is None:
            raise LookupError("Експеримент не знайдено")
        experiment.add_measurement(measurement)

    def by_researcher(self, researcher: str) -> list[Experiment]:
        return [
            experiment for experiment in self._repository.all()
            if researcher.casefold() in experiment.researcher.name.casefold()
        ]

    def measurements_in_range(self, bounds: ResultRange) -> list[Measurement]:
        return [
            measurement
            for experiment in self._repository.all()
            for measurement in experiment
            if measurement.value.amount in bounds
        ]

    def report(self) -> list[ExperimentResult]:
        return [
            self._analysis.analyze(experiment)
            for experiment in self._repository.all()
        ]

    def export(self, results: Sequence[ExperimentResult]) -> str:
        return self._exporter.export(results)
