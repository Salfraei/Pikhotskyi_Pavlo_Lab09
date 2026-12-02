"""Спільні pytest fixtures: setup, scope, teardown і тестова ізоляція."""
from __future__ import annotations
from datetime import date
from pathlib import Path
import csv
import pytest
from student_manager.lab06.models import Researcher, Experiment, Measurement, ExperimentResult, ExperimentSeries
from student_manager.lab06.storage import FIELDS

@pytest.fixture
def researcher() -> Researcher:
    return Researcher("Olena Ivanenko")

@pytest.fixture
def result_factory(researcher):
    def create(identifier: int = 1, value: float = 20.0, *, parameter: str = "temperature",
               unit: str = "C", name: str = "Heat", researcher_name: str | None = None):
        researcher_ = researcher if researcher_name is None else Researcher(researcher_name)
        return ExperimentResult(Experiment(identifier, name, researcher_),
                                Measurement(parameter, value, unit, date(2026, 11, 20)))
    return create

@pytest.fixture
def series(result_factory) -> ExperimentSeries:
    return ExperimentSeries([result_factory(1, 10.0), result_factory(2, 20.0), result_factory(3, 30.0)])

@pytest.fixture(scope="module")
def parameter_rules() -> tuple[frozenset[str], frozenset[str]]:
    return frozenset({"temperature", "voltage", "pressure"}), frozenset({"C", "V", "kPa"})

@pytest.fixture
def temporary_csv(tmp_path: Path):
    """Приклад fixture із yield та explicit teardown."""
    created: list[Path] = []
    def write(rows: list[dict[str, object]], name: str = "measurements.csv") -> Path:
        path = tmp_path / name
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        created.append(path)
        return path
    yield write
    for path in created:
        path.unlink(missing_ok=True)

@pytest.fixture
def valid_row() -> dict[str, str]:
    return {"experiment_id": "1", "name": "Heat", "researcher": "Olena",
            "parameter": "temperature", "value": "22.5", "unit": "C", "date": "2026-11-20"}


# Fixtures for independent Lab07 SQL database tests
from sqlalchemy.orm import Session
from student_manager.lab07.database import make_engine, session_factory
from student_manager.lab07.dto import ExperimentInput
from student_manager.lab07.models import Base
from student_manager.lab07.repositories import ExperimentRepository

@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "test.sqlite3"


@pytest.fixture
def session(db_path: Path):
    engine = make_engine(db_path)
    Base.metadata.create_all(engine)
    try:
        with session_factory(engine)() as active:
            yield active
    finally:
        engine.dispose()


@pytest.fixture
def experiments(session: Session) -> ExperimentRepository:
    return ExperimentRepository(session)


@pytest.fixture
def sample() -> ExperimentInput:
    return ExperimentInput(
        name="Test temperature", researcher="Olena Koval", parameter="temperature",
        result=25.5, date=date(2026, 9, 1), notes="Baseline"
    )


# Lab08: isolated ASGI app / HTTPX fixtures
import pytest
import httpx
from student_manager.lab08.api import create_app

@pytest.fixture
def api(tmp_path):
    application = create_app(tmp_path / 'isolated_lab08.sqlite3')
    yield application
    application.state.engine.dispose()

@pytest.fixture
async def client(api):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=api), base_url='http://test') as c:
        yield c

@pytest.fixture
async def seeded(client):
    first = await client.post('/researchers', json={'name':'Олена Коваль'})
    second = await client.post('/researchers', json={'name':'Ігор Мельник'})
    assert first.status_code == 201 and second.status_code == 201
    entries = [
      ('Температура A', 1, 'temperature', 20.0, '2026-10-02'),
      ('Температура B', 1, 'temperature', 30.0, '2026-10-01'),
      ('Тиск', 2, 'pressure', 100.0, '2026-10-03'),
    ]
    for name, researcher_id, parameter, result, date in entries:
        r = await client.post('/experiments', json=dict(name=name, researcher_id=researcher_id, parameter=parameter, result=result, date=date))
        assert r.status_code == 201, r.text
    return client
