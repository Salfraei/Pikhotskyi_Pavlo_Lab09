"""ORM, DB-API, repositories, SQL aggregates and transactional integration tests."""
from __future__ import annotations

import sqlite3
from datetime import date

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from student_manager.lab08.database import make_engine
from student_manager.lab08.dbapi import find_by_researcher, find_by_result_range
from student_manager.lab08.dto import ExperimentInput
from student_manager.lab08.models import Experiment, Researcher
from student_manager.lab08.repositories import ExperimentRepository, ResearcherRepository
from student_manager.lab08.services import ExperimentService



@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "repository_test.sqlite3"

@pytest.fixture
def session(db_path):
    from student_manager.lab08.database import session_factory
    from student_manager.lab08.models import Base
    engine = make_engine(db_path)
    Base.metadata.create_all(engine)
    try:
        with session_factory(engine)() as active:
            yield active
    finally:
        engine.dispose()

@pytest.fixture
def experiments(session):
    return ExperimentRepository(session)

@pytest.fixture
def sample():
    return ExperimentInput(name="Test temperature", researcher="Olena Koval",
        parameter="temperature", result=25.5, date=date(2026, 9, 1), notes="Baseline")

def rec(name="One", researcher="Researcher A", result=15.5, when=date(2026, 1, 2), experiment_id=None):
    return ExperimentInput(name, researcher, "temperature", result, when, experiment_id=experiment_id)


@pytest.mark.integration
def test_sqlite_tables_pk_fk(session, db_path):
    inspector = inspect(session.bind)
    assert set(("researchers", "experiments")) <= set(inspector.get_table_names())
    assert inspector.get_pk_constraint("researchers")["constrained_columns"] == ["id"]
    foreign = inspector.get_foreign_keys("experiments")
    assert len(foreign) == 1
    assert foreign[0]["referred_table"] == "researchers"
    assert foreign[0]["constrained_columns"] == ["researcher_id"]
    with sqlite3.connect(db_path) as db:
        assert db.execute("PRAGMA foreign_key_list(experiments)").fetchone()[2] == "researchers"


@pytest.mark.integration
def test_researcher_create_read_list_update_delete(session):
    repo = ResearcherRepository(session)
    a = repo.add("  Marie Curie  ")
    assert a.id is not None and a.name == "Marie Curie"
    assert repo.get(a.id).name == "Marie Curie"
    assert repo.by_name("Marie Curie").id == a.id
    assert len(repo.list_all()) == 1
    repo.rename(a.id, "M. Curie")
    assert repo.by_name("Marie Curie") is None
    assert repo.by_name("M. Curie").id == a.id
    assert repo.delete(a.id)
    assert repo.get(a.id) is None


@pytest.mark.integration
def test_researcher_invalid_and_missing(session):
    repo = ResearcherRepository(session)
    with pytest.raises(ValueError):
        repo.add("   ")
    assert repo.get(404) is None
    assert repo.rename(404, "A") is None
    assert repo.delete(404) is False


@pytest.mark.integration
def test_researcher_duplicate_unique(session):
    repo = ResearcherRepository(session)
    repo.add("Same")
    with pytest.raises(IntegrityError):
        repo.add("Same")
    session.rollback()
    assert len(repo.list_all()) == 1


@pytest.mark.integration
def test_experiment_full_crud(experiments, sample):
    saved = experiments.insert(sample)
    assert saved.id is not None
    loaded = experiments.get(saved.id)
    assert loaded.name == "Test temperature" and loaded.notes == "Baseline"
    assert loaded.result == pytest.approx(25.5)
    updated = experiments.update(saved.id, result=30.25, name="Corrected", notes="Checked", date_value=date(2026, 9, 2))
    assert updated.result == pytest.approx(30.25)
    assert updated.name == "Corrected" and updated.notes == "Checked"
    assert updated.date == date(2026, 9, 2)
    assert experiments.delete(saved.id)
    assert experiments.get(saved.id) is None


@pytest.mark.integration
def test_missing_experiment_crud(experiments):
    assert experiments.get(1000) is None
    assert experiments.update(1000, result=5) is None
    assert not experiments.delete(1000)


@pytest.mark.integration
def test_one_to_many_researcher(experiments, session):
    experiments.insert(rec(name="E1", researcher="A", result=1))
    experiments.insert(rec(name="E2", researcher="A", result=2))
    researchers = session.scalars(select(Researcher)).all()
    assert len(researchers) == 1
    assert len(researchers[0].experiments) == 2


@pytest.mark.integration
def test_researcher_delete_with_experiments_restricted(session, experiments):
    experiments.insert(rec())
    researcher = ResearcherRepository(session).by_name("Researcher A")
    with pytest.raises(IntegrityError):
        ResearcherRepository(session).delete(researcher.id)
    assert ResearcherRepository(session).get(researcher.id) is not None


@pytest.mark.integration
def test_filter_by_researcher(session, experiments):
    experiments.insert(rec("E1", "A", 10))
    experiments.insert(rec("E2", "B", 20))
    experiments.insert(rec("E3", "A", 30))
    service = ExperimentService(experiments)
    assert [e.name for e in service.find_by_researcher("A")] == ["E1", "E3"]
    assert service.find_by_researcher("Absent") == []


@pytest.mark.integration
@pytest.mark.parametrize("bounds,expected", [((10, 20), [10.0, 20.0]), ((20, 20), [20.0]), ((21, 29), []), ((0, 100), [10.0, 20.0, 30.0])])
def test_range_filter(session, experiments, bounds, expected):
    for n in (10, 20, 30):
        experiments.insert(rec(name=f"E{n}", result=n))
    assert [e.result for e in ExperimentService(experiments).between(*bounds)] == expected


def test_range_invalid(experiments):
    with pytest.raises(ValueError, match="minimum"):
        experiments.range_filter(10, 1)


@pytest.mark.integration
def test_aggregation_avg_min_max(session, experiments):
    experiments.insert(rec("E1", "A", 10))
    experiments.insert(rec("E2", "A", 20))
    experiments.insert(rec("E3", "B", 30))
    service = ExperimentService(experiments)
    a = service.statistics()
    assert (a.count, a.average, a.minimum, a.maximum) == (3, 20.0, 10.0, 30.0)
    b = service.statistics("A")
    assert (b.count, b.average, b.minimum, b.maximum) == (2, 15.0, 10.0, 20.0)


@pytest.mark.integration
def test_empty_aggregates(experiments):
    stats = experiments.summary()
    assert stats.count == 0
    assert stats.average is None and stats.minimum is None and stats.maximum is None


@pytest.mark.integration
def test_date_sorting(experiments):
    experiments.insert(rec("Middle", "A", 5, date(2026, 6, 5)))
    experiments.insert(rec("First", "A", 5, date(2026, 1, 1)))
    experiments.insert(rec("Last", "A", 5, date(2026, 12, 10)))
    assert [e.name for e in experiments.ordered_by_date()] == ["First", "Middle", "Last"]
    assert [e.name for e in experiments.ordered_by_date(descending=True)] == ["Last", "Middle", "First"]


@pytest.mark.integration
def test_batch_insert_commit(session, experiments):
    created = ExperimentService(experiments).add_series([
        rec("E1", "One", 5), rec("E2", "Two", 8), rec("E3", "One", 10)
    ])
    assert len(created) == 3 and experiments.summary().count == 3
    session.expire_all()
    assert session.scalar(select(Researcher).where(Researcher.name == "Two")) is not None


@pytest.mark.integration
def test_batch_rollback_on_duplicate_id(session, experiments):
    experiments.insert(rec("Existing", "Original", 7, experiment_id=1))
    with pytest.raises(IntegrityError):
        ExperimentService(experiments).add_series([
            rec("TEMP", "Uncommitted", 10, experiment_id=999),
            rec("Duplicate", "Uncommitted", 20, experiment_id=1),
        ])
    session.expire_all()
    assert experiments.summary().count == 1
    assert session.scalar(select(Researcher).where(Researcher.name == "Uncommitted")) is None
    assert experiments.get(999) is None


@pytest.mark.integration
def test_update_invalid_and_db_constraints(experiments, session):
    exp = experiments.insert(rec())
    with pytest.raises(ValueError):
        experiments.update(exp.id, result=float("inf"))
    with pytest.raises(ValueError):
        experiments.update(exp.id, name=" ")
    with pytest.raises(IntegrityError):
        session.add(Experiment(name="Bad", researcher_id=99999, parameter="p", result=10, date=date(2026, 1, 1)))
        session.commit()
    session.rollback()


@pytest.mark.integration
def test_sql_injection_not_executed(experiments, db_path):
    experiments.insert(rec("One", "Safe", 100))
    assert len(find_by_researcher(db_path, "Safe")) == 1
    assert find_by_researcher(db_path, "Safe' OR 1=1 --") == []
    assert find_by_result_range(db_path, 95, 105) == [(1, 100.0)]


@pytest.mark.integration
def test_dbapi_range_error(db_path, experiments):
    with pytest.raises(ValueError):
        find_by_result_range(db_path, 10, 2)


@pytest.mark.integration
def test_real_file_persists_between_engines(db_path, session, experiments):
    experiments.insert(rec(name="Persistent"))
    with make_engine(db_path).connect() as connection:
        count = connection.exec_driver_sql("SELECT COUNT(*) FROM experiments").scalar_one()
        assert count == 1


def test_dto_missing_name():
    with pytest.raises(ValueError, match="name"):
        rec(name="  ")


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), -float("inf"), 1e16, "abc", True])
def test_dto_reject_non_numeric_result(invalid):
    with pytest.raises(ValueError, match="result"):
        rec(result=invalid)


def test_dto_bad_date():
    with pytest.raises(ValueError, match="date"):
        ExperimentInput("X", "Y", "p", 2.0, "2026-01-01")


def test_dto_bad_id():
    with pytest.raises(ValueError, match="experiment_id"):
        rec(experiment_id=-1)


def test_dto_bad_parameter():
    with pytest.raises(ValueError, match="parameter"):
        ExperimentInput("X", "Y", "", 2.0, date(2026, 1, 1))
