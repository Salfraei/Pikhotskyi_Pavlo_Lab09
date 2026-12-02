"""Alembic migrations are actually applied to separate SQLite test files."""
from __future__ import annotations
import sqlite3
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

ROOT = Path(__file__).resolve().parents[1]


def alembic_config(path: Path) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{path.resolve().as_posix()}")
    return cfg


def columns(path: Path) -> list[str]:
    with sqlite3.connect(path) as connection:
        return [row[1] for row in connection.execute("PRAGMA table_info(experiments)")]


@pytest.mark.integration
def test_migration_upgrade_0001_to_head(tmp_path):
    path = tmp_path / "migrate.sqlite3"
    config = alembic_config(path)
    command.upgrade(config, "0001_initial")
    assert "notes" not in columns(path)
    command.upgrade(config, "head")
    assert "notes" in columns(path)
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0002_notes"


@pytest.mark.integration
def test_migration_downgrade_and_restore(tmp_path):
    path = tmp_path / "migrate2.sqlite3"
    config = alembic_config(path)
    command.upgrade(config, "head")
    command.downgrade(config, "0001_initial")
    assert "notes" not in columns(path)
    command.upgrade(config, "head")
    assert "notes" in columns(path)


@pytest.mark.integration
def test_initial_schema_foreign_keys(tmp_path):
    path = tmp_path / "migrate3.sqlite3"
    command.upgrade(alembic_config(path), "head")
    with sqlite3.connect(path) as conn:
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"researchers", "experiments", "alembic_version"} <= tables
        assert conn.execute("PRAGMA foreign_key_list(experiments)").fetchone()[2] == "researchers"
