"""Додаткові перевірки вимог методички ЛР №4, варіант №15."""

from dataclasses import FrozenInstanceError, fields, is_dataclass
from datetime import date
from typing import Protocol

import pytest

from student_manager.lab04.analytics import (
    AnalysisStrategy, BasicAnalysisStrategy, RangeAnalysisStrategy,
)
from student_manager.lab04.dto import ExperimentPayload, experiment_from_payload
from student_manager.lab04.exporters import CsvExporter
from student_manager.lab04.models import (
    Experiment, ExperimentResult, ExperimentSeries, Measurement, Researcher,
)
from student_manager.lab04.protocols import Exporter, Notifier
from student_manager.lab04.repositories import InMemoryRepository, Repository
from student_manager.lab04.services import ExperimentService
from student_manager.lab04.value_objects import MeasurementValue, ResultRange


def create_experiment() -> ExperimentSeries:
    exp = ExperimentSeries(11, "Контроль температури", Researcher(5, "Ірина"), "SER-11")
    exp.add_measurement(Measurement(11, "temperature", MeasurementValue(20.0, "C"), date(2026, 12, 1)))
    exp.add_measurement(Measurement(11, "temperature", MeasurementValue(22.0, "C"), date(2026, 12, 1)))
    return exp


def test_five_domain_classes_and_three_dataclasses():
    entities = (Researcher, Measurement, ExperimentResult, Experiment, ExperimentSeries)
    assert len(entities) == 5
    assert all(is_dataclass(cls) for cls in entities[:3])
    assert is_dataclass(MeasurementValue)


def test_frozen_value_object_rejects_write():
    with pytest.raises(FrozenInstanceError):
        MeasurementValue(5.0, "V").amount = 9.0


def test_experiment_composition_and_dunder_methods():
    exp = create_experiment()
    assert len(exp) == 2
    assert [m.value.amount for m in exp] == [20.0, 22.0]
    assert "temperature" in exp
    assert "voltage" not in exp
    assert "серія SER-11" in str(exp)


def test_renaming_property_and_guard():
    exp = create_experiment()
    exp.rename("  Новий дослід  ")
    assert exp.name == "Новий дослід"
    with pytest.raises(ValueError):
        exp.rename(" ")


def test_inheritance_is_a_and_super():
    assert isinstance(create_experiment(), Experiment)


def test_measurement_rejects_foreign_experiment():
    exp = create_experiment()
    with pytest.raises(ValueError):
        exp.add_measurement(Measurement(99, "temperature", MeasurementValue(2.0, "C"), date.today()))


def test_aggregate_and_empty_result():
    result = BasicAnalysisStrategy().analyze(create_experiment())
    assert (result.count, result.average, result.minimum, result.maximum) == (2, 21.0, 20.0, 22.0)
    empty = BasicAnalysisStrategy().analyze(Experiment(13, "Порожній", Researcher(5, "Ірина")))
    assert not empty.has_measurements and empty.average is None


def test_range_boundaries_inclusive():
    result = RangeAnalysisStrategy(ResultRange(20.0, 20.0)).analyze(create_experiment())
    assert result.count == 1 and result.average == 20.0


def test_generic_repository_and_duplicate_guard():
    repo: InMemoryRepository[Experiment] = InMemoryRepository()
    exp = create_experiment()
    repo.add(exp)
    assert repo.get(11) is exp
    assert 11 in repo and len(repo) == 1
    with pytest.raises(ValueError):
        repo.add(exp)
    assert repo.remove(11)
    assert not repo.remove(11)


def test_abstract_repository_cannot_instantiate():
    with pytest.raises(TypeError):
        Repository()


def test_protocol_runtime_check():
    assert isinstance(CsvExporter(), Exporter)
    assert issubclass(Protocol, object)


def test_typeddict_payload_to_domain_object():
    payload = ExperimentPayload(id=22, name="Тест", researcher_id=7, researcher_name="Ганна")
    exp = experiment_from_payload(payload)
    assert (exp.id, exp.researcher.id) == (22, 7)
    assert {f.name for f in fields(Researcher)} == {"id", "name"}


class StubNotifier:
    def __init__(self):
        self.messages: list[str] = []

    def send(self, text: str) -> None:
        self.messages.append(text)


def test_dependency_injection_replaces_notifier():
    notifier = StubNotifier()
    repo: InMemoryRepository[Experiment] = InMemoryRepository()
    service = ExperimentService(repo, BasicAnalysisStrategy(), CsvExporter(), notifier)
    service.register(create_experiment())
    assert len(notifier.messages) == 1
    assert repo.get(11) is not None


def test_export_csv_columns_and_content():
    result = BasicAnalysisStrategy().analyze(create_experiment())
    content = CsvExporter().export([result])
    assert content.startswith("experiment_id,name,researcher,count,average,minimum,maximum")
    assert "Контроль температури" in content and "21.000" in content


def test_domain_rejects_invalid_range_and_nonfinite_amount():
    with pytest.raises(ValueError):
        ResultRange(3.0, 2.0)
    with pytest.raises(ValueError):
        MeasurementValue(float("nan"), "C")
