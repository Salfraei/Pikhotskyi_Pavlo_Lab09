import pytest
from student_manager.lab09.analytics import generate_results, statistics_python, score_sequential
from student_manager.lab09.parallel import (
    statistics_threads, statistics_processes, score_threads, score_processes,
    safe_increment_example, raw_process_example, _chunks)

@pytest.mark.parametrize('workers', [1,2,4,8])
def test_threaded_statistics(workers):
    vals=generate_results(101)
    a,b=statistics_threads(vals,workers),statistics_python(vals)
    for key in b: assert a[key]==pytest.approx(b[key],abs=1e-8)

@pytest.mark.parametrize('workers', [1,2,4])
def test_process_statistics(workers):
    vals=generate_results(117)
    a,b=statistics_processes(vals,workers),statistics_python(vals)
    for key in b: assert a[key]==pytest.approx(b[key],abs=1e-8)


def test_empty_parallel():
    assert statistics_threads([])['count']==0
    assert statistics_processes([])['count']==0


def test_invalid_workers():
    with pytest.raises(ValueError): _chunks([1,2],0)


def test_chunks_preserve_order():
    assert sum(_chunks([1,2,3,4,5,6,7],3),[])==[1,2,3,4,5,6,7]


def test_cpu_threads_match_baseline():
    v=[1,2,3,4,5]
    assert score_threads(v,3,10)==pytest.approx(score_sequential(v,10))


def test_cpu_processes_match_baseline():
    v=[1,2,3,4,5]
    assert score_processes(v,2,10)==pytest.approx(score_sequential(v,10))

@pytest.mark.parametrize('n,each', [(1,20),(2,30),(4,50),(8,20)])
def test_lock_counter(n,each):
    assert safe_increment_example(n,each)==n*each


def test_raw_process():
    assert raw_process_example(7)==49
