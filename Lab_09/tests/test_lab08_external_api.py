from __future__ import annotations
import asyncio
from collections import Counter
import pytest
import httpx
from student_manager.lab08.external_api import fetch_json_with_retry, fetch_many_statistics

async def test_fetch_success():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'result':42})),base_url='http://test') as client:
        assert await fetch_json_with_retry(client,'/demo')=={'result':42}

async def test_retry_503_eventually_success():
    counter=Counter()
    def respond(request):
        counter['requests']+=1
        if counter['requests']<3:return httpx.Response(503,json={'error':'busy'})
        return httpx.Response(200,json={'ok':True})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond),base_url='http://test') as client:
        assert await fetch_json_with_retry(client,'/test',attempts=3,backoff=0)=={'ok':True}
        assert counter['requests']==3

async def test_http_404_not_retried():
    calls=[]
    def respond(req):
        calls.append(req)
        return httpx.Response(404,json={'detail':'missing'})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond),base_url='http://test') as c:
        with pytest.raises(httpx.HTTPStatusError) as error:
            await fetch_json_with_retry(c,'/missing',backoff=0)
    assert error.value.response.status_code==404 and len(calls)==1

async def test_503_retry_exhausted():
    calls=[]
    def respond(req):
        calls.append(req)
        return httpx.Response(503)
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond),base_url='http://test') as c:
        with pytest.raises(httpx.HTTPStatusError):
            await fetch_json_with_retry(c,'/bad',attempts=2,backoff=0)
    assert len(calls)==2

async def test_connection_error_then_success():
    calls=[]
    def respond(req):
        calls.append(req)
        if len(calls)==1:raise httpx.ConnectError('offline',request=req)
        return httpx.Response(200,json={'ready':1})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond),base_url='http://test') as c:
        assert await fetch_json_with_retry(c,'/ok',attempts=2,backoff=0)=={'ready':1}

async def test_connection_retry_exhausted():
    def respond(req):raise httpx.ConnectError('offline',request=req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond),base_url='http://test') as c:
        with pytest.raises(httpx.ConnectError):await fetch_json_with_retry(c,'/ok',attempts=2,backoff=0)

async def test_invalid_attempts():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda req:httpx.Response(200)),base_url='http://test') as c:
        with pytest.raises(ValueError,match='attempts'):await fetch_json_with_retry(c,'/ok',attempts=0)

async def test_non_object_json_rejected():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda req:httpx.Response(200,json=['not','dict'])),base_url='http://test') as c:
        with pytest.raises(ValueError,match='object'):await fetch_json_with_retry(c,'/ok')

async def test_json_bad_content_rejected():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda req:httpx.Response(200,text='oops')),base_url='http://test') as c:
        with pytest.raises(ValueError):await fetch_json_with_retry(c,'/ok')

async def test_concurrency_semaphore():
    concurrent=0
    peak=0
    async def respond(request):
        nonlocal concurrent,peak
        concurrent+=1
        peak=max(peak,concurrent)
        await asyncio.sleep(0.008)
        concurrent-=1
        id=int(request.url.path.split('/')[2])
        return httpx.Response(200,json={'researcher_id':id,'researcher':'Test','count':id,'average':None,'minimum':None,'maximum':None})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond),base_url='http://test') as c:
        r=await fetch_many_statistics([1,2,3,4,5,6,7],c,concurrency=2,backoff=0)
    assert len(r)==7 and peak<=2 and peak==2
    assert r[0]['researcher_id']==1

async def test_timeout_tasks_cancelled():
    async def slow(req):
        await asyncio.sleep(0.25)
        return httpx.Response(200,json={'ok':True})
    async with httpx.AsyncClient(transport=httpx.MockTransport(slow),base_url='http://test') as c:
        with pytest.raises(TimeoutError):
            await fetch_many_statistics([1,2,3],c,timeout_seconds=0.01)

@pytest.mark.parametrize('bad_args', [{'concurrency':0},{'timeout_seconds':0}])
async def test_invalid_concurrency_timeout(bad_args):
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda req:httpx.Response(200)),base_url='http://test') as c:
        with pytest.raises(ValueError):await fetch_many_statistics([1],c,**bad_args)

async def test_batch_http_500_failure():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda req:httpx.Response(500)),base_url='http://test') as c:
        with pytest.raises(httpx.HTTPStatusError):await fetch_many_statistics([1,2],c,attempts=2,backoff=0)
