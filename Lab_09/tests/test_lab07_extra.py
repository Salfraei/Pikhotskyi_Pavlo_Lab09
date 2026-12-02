"""Extra Lab07 checks: DB-API constraints and isolated migrations."""
from __future__ import annotations
import sqlite3
from datetime import date
import pytest
from student_manager.lab07.database import make_engine
from student_manager.lab07.dto import ExperimentInput
from student_manager.lab07.repositories import ExperimentRepository
from student_manager.lab07.services import ExperimentService
from sqlalchemy import select
from student_manager.lab07.models import Researcher

@pytest.mark.integration
def test_foreign_keys_enabled_even_in_dbapi(db_path, experiments):
    with sqlite3.connect(db_path) as connection:
        connection.execute("PRAGMA foreign_keys=ON")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO experiments (name,researcher_id,parameter,result,date) VALUES (?,?,?,?,?)",
                               ("Orphan",999,"pressure",22.0,"2026-11-01"))

@pytest.mark.integration
def test_atomic_batch_rollback_preserves_prior_data(session, experiments):
    base = ExperimentInput("Base", "Koval", "temperature", 10.0, date(2026, 9, 1))
    experiments.insert(base)
    before = experiments.summary()
    with pytest.raises(ValueError):
        # Construct the invalid value lazily so the second record triggers failure inside transaction.
        def records():
            yield ExperimentInput("Valid temp", "New Researcher", "voltage", 12.0, date(2026, 9, 2))
            yield ExperimentInput("Invalid", "New Researcher", "pressure", float("nan"), date(2026, 9, 3))
        ExperimentService(experiments).add_series(records())
    session.expire_all()
    assert experiments.summary() == before
    assert session.scalar(select(Researcher).where(Researcher.name == "New Researcher")) is None
