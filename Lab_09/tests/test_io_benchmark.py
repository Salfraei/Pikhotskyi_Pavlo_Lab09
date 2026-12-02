import csv
import json
from datetime import date
import pytest
from student_manager.lab09.io_data import generate_csv_files
from student_manager.lab09.parallel import read_experiment_file,load_files_sequential,load_files_threads
from student_manager.lab09.profiling import measure_repeated, memory_profile, run_timeit, profile_baseline
from student_manager.lab09.benchmark import (
    benchmark_statistics,benchmark_workers,benchmark_cpu,benchmark_io,benchmark_cache,benchmark_profile)


def test_generate_files(tmp_path):
    paths=generate_csv_files(tmp_path,3,10)
    assert len(paths)==3 and all(p.is_file() for p in paths)
    assert read_experiment_file(paths[0])[0]==10


def test_csv_has_expected_columns(tmp_path):
    paths=generate_csv_files(tmp_path,1,2)
    with paths[0].open(encoding='utf8',newline='') as f:
        assert list(csv.DictReader(f))[0].keys()=={'experiment_id','name','researcher','parameter','result','date'}


def test_read_file_nonexistent(tmp_path):
    with pytest.raises(FileNotFoundError):read_experiment_file(tmp_path/'missing.csv')


def test_threaded_io_equals_sequential(tmp_path):
    paths=generate_csv_files(tmp_path,8,15)
    assert load_files_threads(paths,4)==load_files_sequential(paths)

@pytest.mark.parametrize('file_count,rows', [(0,1),(1,-1)])
def test_bad_io_generation(tmp_path,file_count,rows):
    with pytest.raises(ValueError):generate_csv_files(tmp_path,file_count,rows)


def test_benchmark_statistics_small(tmp_path):
    rows=benchmark_statistics(tmp_path,(60,),1,2)
    assert len(rows)==4 and (tmp_path/'benchmark_results.csv').exists()
    assert all(r['verified'] for r in rows)


def test_benchmark_workers_small(tmp_path):
    rows=benchmark_workers(tmp_path,(1,2),100,1)
    assert len(rows)==4 and all(r['verified'] for r in rows)


def test_benchmark_cpu_small(tmp_path):
    rows=benchmark_cpu(tmp_path,10,3,1,(1,2))
    assert len(rows)==5 and all(r['verified'] for r in rows)


def test_benchmark_io_small(tmp_path):
    rows=benchmark_io(tmp_path,tmp_path/'inputs',1)
    assert len(rows)==2 and rows[0]['records']==24000


def test_benchmark_cache(tmp_path):
    report=benchmark_cache(tmp_path)
    assert report['invalidated'] and report['hits']>=1 and report['misses']==2
    assert json.loads((tmp_path/'cache_benchmark.json').read_text())['invalidated']


def test_benchmark_profile(tmp_path):
    report=benchmark_profile(tmp_path)
    assert report['ncalls']>=1 and report['python_peak_mib']>=0
    assert (tmp_path/'cprofile_top20.txt').exists()


def test_profile_exact_function(tmp_path):
    data=profile_baseline([1,2,3],tmp_path/'profile.txt')
    assert 'statistics_python' in (tmp_path/'profile.txt').read_text()
    assert data['mean']==2


def test_measure_repeats():
    median,times,value=measure_repeated(lambda: 42,3)
    assert len(times)==3 and median>=0 and value==42


def test_bad_repeats():
    with pytest.raises(ValueError):measure_repeated(lambda: True,0)


def test_memory_profile():
    result,memory=memory_profile(lambda:[1,2,3])
    assert result==[1,2,3] and memory>=0


def test_timeit():
    assert run_timeit(lambda:2+2,3)>=0
