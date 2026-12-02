from datetime import date
from math import inf, nan
import pytest
from pydantic import ValidationError
from student_manager.lab08.schemas import (
    ExperimentCreate, ExperimentUpdate, ResearcherCreate, ResearcherBatchRequest
)
from student_manager.lab08.dto import ExperimentInput

@pytest.mark.parametrize('name', ['Олена Коваль', '  Олена  ', 'А'])
def test_valid_researcher(name):
    obj = ResearcherCreate(name=name)
    assert obj.name == name.strip()

@pytest.mark.parametrize('name', ['', '  ', 'x'*121])
def test_invalid_researcher(name):
    with pytest.raises(ValidationError): ResearcherCreate(name=name)

@pytest.mark.parametrize('result', [-1e12,-2.1,0,42.5,1e12])
def test_valid_result_boundaries(result):
    model=ExperimentCreate(name='Експеримент',researcher_id=1,parameter='temperature',result=result,date=date(2026,1,1))
    assert model.result == pytest.approx(result)

@pytest.mark.parametrize('result', [-1e13,1e13,nan,inf,-inf,'bad'])
def test_invalid_result(result):
    with pytest.raises(ValidationError):
        ExperimentCreate(name='X', researcher_id=1, parameter='temperature', result=result, date='2026-01-01')

@pytest.mark.parametrize('field, value', [('name',''),('name','   '),('parameter','  '),('researcher_id',0),('date','bad')])
def test_invalid_experiment_fields(field,value):
    data=dict(name='Good',researcher_id=1,parameter='temperature',result=2,date='2026-01-01')
    data[field]=value
    with pytest.raises(ValidationError): ExperimentCreate(**data)

def test_patch_none_notes_allowed():
    p=ExperimentUpdate(notes=None)
    assert p.model_dump(exclude_unset=True)=={'notes': None}

def test_patch_ignores_unset():
    p=ExperimentUpdate(result=2.0)
    assert p.model_dump(exclude_unset=True)=={'result': 2.0}

@pytest.mark.parametrize('ids', [[],[-1],[1,1], [0,2],list(range(1,32))])
def test_invalid_batch_ids(ids):
    with pytest.raises(ValidationError): ResearcherBatchRequest(researcher_ids=ids)

def test_valid_batch_defaults():
    obj=ResearcherBatchRequest(researcher_ids=[1,2])
    assert (obj.concurrency,obj.attempts)==(3,3)

def test_domain_validation_exception():
    with pytest.raises(ValueError,match='finite'):
        ExperimentInput('X','Y','temperature',float('inf'),date(2026,1,1))

def test_domain_value_object():
    obj=ExperimentInput('X','Y','temperature',23.0,date(2026,1,1))
    assert obj.date.year==2026
