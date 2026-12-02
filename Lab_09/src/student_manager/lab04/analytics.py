"""Стратегії розрахунку статистики, відкриті для розширення (OCP)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from statistics import fmean

from student_manager.lab04.models import Experiment, ExperimentResult
from student_manager.lab04.value_objects import ResultRange


class AnalysisStrategy(ABC):
    @abstractmethod
    def analyze(self, experiment: Experiment) -> ExperimentResult: ...


class BasicAnalysisStrategy(AnalysisStrategy):
    def analyze(self, experiment: Experiment) -> ExperimentResult:
        values = [item.value.amount for item in experiment]
        return ExperimentResult(
            experiment_id=experiment.id,
            name=experiment.name,
            researcher=experiment.researcher.name,
            count=len(values),
            average=fmean(values) if values else None,
            minimum=min(values) if values else None,
            maximum=max(values) if values else None,
        )


class RangeAnalysisStrategy(AnalysisStrategy):
    def __init__(self, bounds: ResultRange) -> None:
        self._bounds = bounds

    def analyze(self, experiment: Experiment) -> ExperimentResult:
        filtered = Experiment(
            experiment.id, experiment.name, experiment.researcher
        )
        for measurement in experiment:
            if measurement.value.amount in self._bounds:
                filtered.add_measurement(measurement)
        return BasicAnalysisStrategy().analyze(filtered)
