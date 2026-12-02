"""Mock, fake, side_effect, interaction verification, async source."""
import asyncio
from unittest.mock import Mock, AsyncMock
import pytest
from student_manager.lab06.services import (ExperimentRepository,ExperimentService,Reporter,Repository,TextReporter)
from student_manager.lab06.async_source import AsyncMeasurementService
from student_manager.lab06.exceptions import RepositoryError


def test_repo_add_get(result_factory):
    repo=ExperimentRepository()
    value=result_factory(42)
    repo.add(value)
    assert repo.get(42) is value
    assert repo.all()==[value]

def test_repo_missing():
    assert ExperimentRepository().get(123) is None

def test_repo_duplicate(result_factory):
    repo=ExperimentRepository()
    repo.add(result_factory(2))
    with pytest.raises(RepositoryError,match="Повторний"):
        repo.add(result_factory(2))

def test_service_fake_repository(result_factory):
    class FakeRepository:
        def __init__(self): self.items=[]
        def add(self,item): self.items.append(item)
        def all(self): return list(self.items)
    fake=FakeRepository()
    service=ExperimentService(fake,TextReporter())
    assert service.add_many([result_factory(1,10),result_factory(2,30)])==2
    assert service.summarize()== {"count":2,"average":20.0,"minimum":10,"maximum":30}

def test_service_empty():
    service=ExperimentService(ExperimentRepository(),TextReporter())
    assert service.summarize()=={"count":0,"average":None,"minimum":None,"maximum":None}

def test_service_with_mock_returns(result_factory):
    repo=Mock(spec=Repository)
    reporter=Mock(spec=Reporter)
    record=result_factory(4)
    repo.all.return_value=[record]
    reporter.publish.return_value="REPORTED-42"
    service=ExperimentService(repo, reporter)
    assert service.publish()=="REPORTED-42"
    repo.all.assert_called_once_with()
    reporter.publish.assert_called_once_with({"count":1,"average":20.0,"minimum":20.0,"maximum":20.0})

def test_service_interaction_on_add(result_factory):
    repo=Mock(spec=Repository)
    service=ExperimentService(repo,Mock(spec=Reporter))
    record=result_factory()
    service.add_many([record])
    repo.add.assert_called_once_with(record)

def test_service_side_effect(result_factory):
    repo=Mock(spec=Repository)
    repo.add.side_effect=RepositoryError("Database unavailable")
    reporter=Mock(spec=Reporter)
    service=ExperimentService(repo,reporter)
    with pytest.raises(RepositoryError,match="Database"):
        service.add_many([result_factory()])
    reporter.publish.assert_not_called()

def test_reporter():
    assert TextReporter().publish({"count":0,"average":None})=="Records: 0; average: None"

def test_async_mock_value():
    client=AsyncMock()
    client.fetch.return_value={"value":19.25}
    service=AsyncMeasurementService(client)
    assert asyncio.run(service.get_value(7))==pytest.approx(19.25)
    client.fetch.assert_awaited_once_with(7)

def test_async_mock_failure():
    client=AsyncMock()
    client.fetch.side_effect=ConnectionError("Offline")
    with pytest.raises(ConnectionError,match="Offline"):
        asyncio.run(AsyncMeasurementService(client).get_value(8))
    client.fetch.assert_awaited_once_with(8)

@pytest.mark.parametrize("value",["21",None,True])
def test_async_invalid_payload(value):
    client=AsyncMock()
    client.fetch.return_value={"value":value}
    with pytest.raises(ValueError,match="числове"):
        asyncio.run(AsyncMeasurementService(client).get_value(7))

def test_monkeypatch_method(monkeypatch,result_factory):
    repo=ExperimentRepository()
    monkeypatch.setattr(repo,"all",lambda:[result_factory(25,99)])
    service=ExperimentService(repo,TextReporter())
    assert service.summarize()["average"]==pytest.approx(99)


def test_statistics_by_parameter(result_factory):
    repo=ExperimentRepository()
    repo.add(result_factory(1,20))
    repo.add(result_factory(2,30))
    repo.add(result_factory(3,5,parameter="voltage",unit="V"))
    groups=ExperimentService(repo,TextReporter()).statistics_by_parameter()
    assert groups["temperature [C]"]["average"] == pytest.approx(25.0)
    assert groups["temperature [C]"]["count"] == 2
    assert groups["voltage [V]"]["average"] == 5.0

def test_statistics_by_parameter_empty():
    assert ExperimentService(ExperimentRepository(), TextReporter()).statistics_by_parameter() == {}
