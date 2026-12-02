from __future__ import annotations
import sys
import httpx
import pytest
from student_manager.lab08 import main
import student_manager.lab08.api as api_module

@pytest.mark.integration
async def test_in_process_demo(tmp_path):
    result=await main.demo(tmp_path/'demo.sqlite3', reset=True)
    assert 'POST /experiments -> 201' in result
    assert 'POST /experiments/batch-statistics -> 200' in result
    assert 'POST invalid experiment -> 422' in result


def test_main_cli_argument(tmp_path, monkeypatch, capsys):
    path=tmp_path/'cli.sqlite3'
    monkeypatch.setattr(sys,'argv',['experiments-lab08','--db',str(path),'--reset'])
    main.main()
    output=capsys.readouterr().out
    assert 'Лабораторна №8 / варіант №15' in output
    assert path.exists()

@pytest.mark.integration
async def test_async_batch_timeout(seeded, monkeypatch):
    async def fail(*args,**kwargs):
        raise TimeoutError('simulated')
    monkeypatch.setattr(api_module,'fetch_many_statistics',fail)
    r=await seeded.post('/experiments/batch-statistics',json={'researcher_ids':[1]})
    assert r.status_code==504

@pytest.mark.integration
async def test_async_batch_http_503(seeded, monkeypatch):
    async def fail(*args,**kwargs):
        request=httpx.Request('GET','http://test/downstream')
        response=httpx.Response(503,request=request)
        raise httpx.HTTPStatusError('unavailable',request=request,response=response)
    monkeypatch.setattr(api_module,'fetch_many_statistics',fail)
    r=await seeded.post('/experiments/batch-statistics',json={'researcher_ids':[1]})
    assert r.status_code==502

@pytest.mark.integration
async def test_async_batch_connection_failure(seeded, monkeypatch):
    async def fail(*args,**kwargs):
        raise httpx.ConnectError('offline',request=httpx.Request('GET','http://test'))
    monkeypatch.setattr(api_module,'fetch_many_statistics',fail)
    r=await seeded.post('/experiments/batch-statistics',json={'researcher_ids':[1]})
    assert r.status_code==502
