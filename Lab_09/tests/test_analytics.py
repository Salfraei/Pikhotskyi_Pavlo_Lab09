import math
import pytest
from datetime import date
from student_manager.lab09.analytics import (
    generate_results, statistics_python, statistics_numpy, range_filter_python,
    range_filter_numpy, researcher_statistics, expensive_score, score_sequential)
from student_manager.lab09.models import ExperimentResult


@pytest.mark.parametrize('count', [0,1,5,100,1000])
def test_generation_counts(count):
    assert len(generate_results(count))==count


def test_seed_reproducibility():
    assert generate_results(30,15)==generate_results(30,15)
    assert generate_results(30,15)!=generate_results(30,16)


def test_negative_count():
    with pytest.raises(ValueError): generate_results(-1)

@pytest.mark.parametrize('values,average,std', [([],0,0),([5],5,0),([0,10],5,5),([-1,1],0,1)])
def test_stats(values,average,std):
    py=statistics_python(values); np=statistics_numpy(values)
    assert py['average']==pytest.approx(average) and np['average']==pytest.approx(average)
    assert py['std']==pytest.approx(std) and np['std']==pytest.approx(std)
    assert py['count']==np['count']==len(values)

@pytest.mark.parametrize('count', [1,10,100,1000,10000])
def test_numpy_matches_python(count):
    vals=generate_results(count)
    p,n=statistics_python(vals),statistics_numpy(vals)
    for key in p: assert p[key]==pytest.approx(n[key], rel=1e-9,abs=1e-9)


def test_variance_population():
    assert statistics_python([1,2,3])['std']==pytest.approx(math.sqrt(2/3))


def test_range_filters():
    values=[0,1,2,3,4,5]
    assert range_filter_python(values,1,4)==range_filter_numpy(values,1,4)==[1,2,3,4]


def test_range_filter_single():
    assert range_filter_numpy([1,2,3],2,2)==[2]

@pytest.mark.parametrize('func', [range_filter_python,range_filter_numpy])
def test_bad_range(func):
    with pytest.raises(ValueError): func([0,1],3,2)


def test_researcher_group_stats():
    rows=[ExperimentResult(1,'A','Olena','x',2,date(2026,1,1)),
          ExperimentResult(2,'B','Olena','x',4,date(2026,1,1)),
          ExperimentResult(3,'C','Taras','x',8,date(2026,1,1))]
    grouped=researcher_statistics(rows)
    assert grouped['Olena']['average']==3 and grouped['Taras']['average']==8


def test_researcher_empty():
    assert researcher_statistics([])=={}


def test_expensive_score_nonnegative():
    assert expensive_score(-4,20)>0


def test_score_reproducible():
    vals=[0.0,-1.0,99.0]
    assert score_sequential(vals,10)==[expensive_score(x,10) for x in vals]


def test_expensive_score_negative_iters():
    with pytest.raises(ValueError): expensive_score(1,-1)
