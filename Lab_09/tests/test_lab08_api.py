import pytest
import httpx

pytestmark = pytest.mark.integration

async def test_health(client):
    r=await client.get('/health')
    assert r.status_code==200 and r.json()['variant']=='15'

async def test_openapi(client):
    r=await client.get('/openapi.json')
    assert r.status_code==200
    paths=r.json()['paths']
    assert '/experiments' in paths and '/experiments/batch-statistics' in paths
    assert '/researchers/{researcher_id}/statistics' in paths

async def test_swagger(client):
    r=await client.get('/docs')
    assert r.status_code==200 and 'swagger' in r.text.lower()

async def test_create_researcher(client):
    r=await client.post('/researchers',json={'name':'Олена Коваль'})
    assert r.status_code==201 and r.json()['id']==1
    assert (await client.get('/researchers/1')).json()['name']=='Олена Коваль'

async def test_duplicate_researcher(client):
    payload={'name':'Олена Коваль'}
    await client.post('/researchers',json=payload)
    r=await client.post('/researchers',json=payload)
    assert r.status_code==409
    assert len((await client.get('/researchers')).json())==1

async def test_researcher_notfound(client):
    assert (await client.get('/researchers/999')).status_code==404

async def test_researchers_list(seeded):
    r=await seeded.get('/researchers')
    assert r.status_code==200 and len(r.json())==2

async def test_experiments_list(seeded):
    r=await seeded.get('/experiments')
    assert [x['id'] for x in r.json()]==[2,1,3]

async def test_experiment_by_id(seeded):
    r=await seeded.get('/experiments/1')
    assert r.status_code==200
    assert r.json()['researcher']=='Олена Коваль'
    assert r.json()['date']=='2026-10-02'

async def test_get_missing_experiment(client):
    assert (await client.get('/experiments/999')).status_code==404

async def test_create_missing_researcher(client):
    r=await client.post('/experiments',json={'name':'X','researcher_id':99,'parameter':'T','result':1,'date':'2026-01-01'})
    assert r.status_code==404

async def test_create_invalid_experiment(client):
    r=await client.post('/experiments',json={'name':'X','researcher_id':1,'parameter':'T','result':1e15,'date':'2026-01-01'})
    assert r.status_code==422

async def test_create_invalid_date(client):
    r=await client.post('/experiments',json={'name':'X','researcher_id':1,'parameter':'T','result':10,'date':'yesterday'})
    assert r.status_code==422

async def test_patch_result(seeded):
    r=await seeded.patch('/experiments/1',json={'result':32.5})
    assert r.status_code==200 and r.json()['result']==pytest.approx(32.5)
    assert (await seeded.get('/experiments/1')).json()['result']==32.5

async def test_patch_notes_nullable(seeded):
    r=await seeded.patch('/experiments/1',json={'notes':'Коментар'})
    assert r.status_code==200 and r.json()['notes']=='Коментар'
    r=await seeded.patch('/experiments/1',json={'notes':None})
    assert r.status_code==200 and r.json()['notes'] is None

async def test_patch_name_date(seeded):
    r=await seeded.patch('/experiments/1',json={'name':'Нова назва','date':'2026-12-01'})
    assert r.status_code==200 and r.json()['name']=='Нова назва' and r.json()['date']=='2026-12-01'

async def test_patch_invalid_none(seeded):
    r=await seeded.patch('/experiments/1',json={'result':None})
    assert r.status_code==422

async def test_patch_unknown(client):
    assert (await client.patch('/experiments/999',json={'result':2})).status_code==404

async def test_delete_experiment(seeded):
    r=await seeded.delete('/experiments/2')
    assert r.status_code==204 and not r.content
    assert (await seeded.get('/experiments/2')).status_code==404

async def test_delete_missing(client):
    assert (await client.delete('/experiments/99')).status_code==404

async def test_researcher_experiments(seeded):
    r=await seeded.get('/researchers/1/experiments')
    assert r.status_code==200 and len(r.json())==2
    assert [x['id'] for x in r.json()]==[2,1]

async def test_researcher_experiments_missing(seeded):
    assert (await seeded.get('/researchers/99/experiments')).status_code==404

async def test_researcher_stats(seeded):
    r=await seeded.get('/researchers/1/statistics')
    assert r.status_code==200
    assert r.json()['count']==2 and r.json()['average']==pytest.approx(25)
    assert r.json()['minimum']==20 and r.json()['maximum']==30

async def test_stats_missing_researcher(seeded):
    assert (await seeded.get('/researchers/99/statistics')).status_code==404

async def test_statistics_empty(client):
    r=await client.get('/experiments/statistics')
    assert r.status_code==200
    assert r.json()=={'count':0,'average':None,'minimum':None,'maximum':None}

async def test_statistics_all(seeded):
    r=await seeded.get('/experiments/statistics')
    assert r.json()['count']==3 and r.json()['average']==pytest.approx(50)

async def test_statistics_by_researcher(seeded):
    r=await seeded.get('/experiments/statistics?researcher=Ігор Мельник')
    assert r.json()['count']==1 and r.json()['average']==100

async def test_statistics_not_found_researcher(seeded):
    assert (await seeded.get('/experiments/statistics?researcher=Невідомий')).json()['count']==0

@pytest.mark.parametrize('params,expected', [
    ({'researcher_id':1},2),({'researcher':'Олена Коваль'},2),
    ({'min_result':25},2),({'max_result':25},1),
    ({'min_result':20,'max_result':30},2),({'offset':1,'limit':1},1),
    ({'researcher_id':2,'max_result':80},0),
])
async def test_filters(seeded,params,expected):
    r=await seeded.get('/experiments',params=params)
    assert r.status_code==200 and len(r.json())==expected

async def test_date_desc(seeded):
    r=await seeded.get('/experiments',params={'date_order':'desc'})
    assert [x['id'] for x in r.json()]==[3,1,2]

@pytest.mark.parametrize('params,status', [
    ({'min_result':50,'max_result':10},400),({'limit':0},422),
    ({'offset':-1},422),({'researcher_id':0},422),({'date_order':'wrong'},422),
])
async def test_invalid_query(seeded,params,status):
    assert (await seeded.get('/experiments',params=params)).status_code==status

async def test_batch_statistics(seeded):
    r=await seeded.post('/experiments/batch-statistics',json={'researcher_ids':[1,2],'concurrency':2})
    assert r.status_code==200, r.text
    assert [x['researcher_id'] for x in r.json()]==[1,2]
    assert [x['count'] for x in r.json()]==[2,1]

async def test_batch_unknown_researcher(seeded):
    r=await seeded.post('/experiments/batch-statistics',json={'researcher_ids':[1,99]})
    assert r.status_code==404

@pytest.mark.parametrize('body', [{'researcher_ids':[]},{'researcher_ids':[1,1]},
                                  {'researcher_ids':[0]},{'researcher_ids':[1], 'concurrency':0},
                                  {'researcher_ids':[1], 'attempts':0}])
async def test_batch_invalid(seeded,body):
    r=await seeded.post('/experiments/batch-statistics',json=body)
    assert r.status_code==422

async def test_isolation(api,client):
    assert (await client.get('/researchers')).json()==[]
    assert api.state.database_path.exists()
