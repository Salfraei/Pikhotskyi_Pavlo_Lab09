"""Модель: нормальні, граничні й помилкові сценарії."""
from datetime import date
import math
import pytest
from student_manager.lab06.exceptions import ValidationError
from student_manager.lab06.models import Researcher, Experiment, Measurement, ExperimentResult, ExperimentSeries


def test_researcher(researcher):
    assert researcher.name == "Olena Ivanenko"

@pytest.mark.parametrize("name", ["", " ", "  \t "])
def test_invalid_researcher(name):
    with pytest.raises(ValidationError, match="Дослідник") as exc_info:
        Researcher(name)
    assert exc_info.value.field == "researcher"

@pytest.mark.parametrize("identifier", [0, -1, -100])
def test_invalid_experiment_id(identifier, researcher):
    with pytest.raises(ValidationError, match="ID"):
        Experiment(identifier, "Test", researcher)

def test_empty_experiment_name(researcher):
    with pytest.raises(ValidationError, match="Назва"):
        Experiment(1, "  ", researcher)

@pytest.mark.parametrize("value", [0.0, -1.5, 3.14159, 1e-8])
def test_measurement_boundary_values(value):
    item = Measurement("temperature", value, "C", date(2026, 11, 20))
    assert item.value == pytest.approx(value)

@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), float("-inf")])
def test_nonfinite_measurement(invalid):
    with pytest.raises(ValidationError) as err:
        Measurement("temperature", invalid, "C", date(2026, 11, 20))
    assert err.value.field == "value"

@pytest.mark.parametrize("field", ["parameter", "unit"])
def test_empty_measurement_parts(field):
    args = {"parameter": "temperature", "value": 10.0, "unit": "C", "recorded_on": date(2026, 11, 20)}
    args[field] = "   "
    with pytest.raises(ValidationError) as error:
        Measurement(**args)
    assert error.value.field == field

def test_bad_date_type():
    with pytest.raises(ValidationError, match="date"):
        Measurement("temperature", 2.0, "C", "2026-11-20")

def test_result_serialization(result_factory):
    record = result_factory(22, 19.5)
    assert record.to_dict() == {"experiment_id":22, "name":"Heat", "researcher":"Olena Ivanenko",
                                 "parameter":"temperature", "value":19.5, "unit":"C", "date":"2026-11-20"}

def test_series_empty():
    empty = ExperimentSeries()
    assert len(empty) == 0
    assert list(empty) == []
    assert empty.average() is None
    assert empty.minimum() is None
    assert empty.maximum() is None

def test_series_add_and_iteration(result_factory):
    series = ExperimentSeries()
    one = result_factory()
    series.add(one)
    assert len(series) == 1
    assert list(series) == [one]

def test_series_average(series):
    assert series.average() == pytest.approx(20.0)

def test_series_min_max(series):
    assert series.minimum() == pytest.approx(10.0)
    assert series.maximum() == pytest.approx(30.0)

def test_series_by_researcher(series):
    assert len(series.by_researcher("OLENA IVANENKO")) == 3
    assert series.by_researcher("Unknown") == []

@pytest.mark.parametrize("bounds,expected", [((10,30),3), ((10,10),1), ((15,25),1), ((31,40),0)])
def test_series_filter(series,bounds,expected):
    assert len(series.in_range(*bounds)) == expected

def test_invalid_range(series):
    with pytest.raises(ValueError, match="minimum"):
        series.in_range(30,10)

def test_series_no_shared_mutable_default(result_factory):
    a,b = ExperimentSeries(), ExperimentSeries()
    a.add(result_factory())
    assert len(a) == 1 and len(b) == 0
