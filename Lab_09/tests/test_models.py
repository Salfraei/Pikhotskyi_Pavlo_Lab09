from datetime import date
import pytest
from student_manager.lab09.models import ExperimentResult, ExperimentSeries, Researcher


@pytest.fixture
def series():
    """Separate Lab09 fixture; the Lab06 conftest fixture has another data model."""
    return ExperimentSeries([
        ExperimentResult(1, "A", "Olena", "temperature", 10.0, date(2026, 1, 1)),
        ExperimentResult(2, "B", "Olena", "temperature", 20.0, date(2026, 1, 3)),
        ExperimentResult(3, "C", "Taras", "voltage", 30.0, date(2026, 1, 2)),
    ])


@pytest.mark.parametrize('identity,name', [(1,'Olena'),(100,'Taras')])
def test_researcher_valid(identity,name):
    assert Researcher(identity,name).name == name

@pytest.mark.parametrize('identity,name', [(0,'A'),(-2,'A'),(1,'')])
def test_researcher_invalid(identity,name):
    with pytest.raises(ValueError): Researcher(identity,name)

@pytest.mark.parametrize('value', [0, -10.5, 100, 1e10])
def test_measurement_boundary(value):
    row=ExperimentResult(1,'A','B','voltage',value,date(2026,1,1))
    assert row.result == value

@pytest.mark.parametrize('value', [float('nan'),float('inf'),float('-inf')])
def test_measurement_nonfinite(value):
    with pytest.raises(ValueError): ExperimentResult(1,'A','B','voltage',value,date(2026,1,1))

@pytest.mark.parametrize('kwargs', [{'experiment_id':0}, {'name':''}, {'researcher':''}, {'parameter':''}])
def test_measurement_invalid(kwargs):
    data=dict(experiment_id=1,name='A',researcher='B',parameter='v',result=4.5,date=date(2026,1,1))
    data.update(kwargs)
    with pytest.raises(ValueError): ExperimentResult(**data)


def test_series_length_and_find(series):
    assert len(series)==3 and len(series.find_by_researcher('OlEnA'))==2
    assert series.find_by_researcher('Missing') == []


def test_series_filter_edges(series):
    assert [x.result for x in series.filter_by_range(10,20)] == [10,20]


def test_series_filter_invalid(series):
    with pytest.raises(ValueError): series.filter_by_range(40,10)


def test_series_sort_date(series):
    assert [x.experiment_id for x in series.ordered_by_date()] == [1,3,2]


def test_series_duplicate(series):
    with pytest.raises(ValueError): series.add(ExperimentResult(1,'A','B','p',4,date(2026,1,1)))


def test_series_update(series):
    old=series.version
    series.update_result(1,50)
    assert series.version == old+1
    assert series.filter_by_range(40,60)[0].result == 50


def test_series_missing_update(series):
    with pytest.raises(KeyError): series.update_result(50,100)


def test_cache_hit_and_invalidation(series):
    one=series.statistics('Olena')
    two=series.statistics('Olena')
    assert one==two and series.cache_hits == 1 and series.cache_misses == 1
    series.update_result(1, 30)
    three=series.statistics('Olena')
    assert three['average'] == 25.0 and three != one and series.cache_misses==2


def test_cache_copy_protection(series):
    value=series.statistics()
    value['average']=999
    assert series.statistics()['average'] == 20


def test_add_invalidates(series):
    series.statistics()
    series.add(ExperimentResult(4,'D','Taras','p',90.0,date(2026,1,4)))
    assert series.statistics()['average'] == pytest.approx(37.5)


def test_empty_series():
    series=ExperimentSeries()
    assert series.statistics()['count']==0 and series.find_by_researcher('A')==[]
