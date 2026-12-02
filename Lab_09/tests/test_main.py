"""CLI and database lifecycle integration testing."""
from __future__ import annotations
import sqlite3

import pytest
from student_manager.lab07.main import demo


@pytest.mark.integration
def test_demo_cli_initial_and_repeat(tmp_path, capsys):
    path = tmp_path / "demo.sqlite3"
    demo(path, reset=True)
    out = capsys.readouterr().out
    assert "варіант №15" in out
    assert "Rollback підтверджено" in out
    assert "Статистика: count=4" in out
    demo(path)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM experiments").fetchone()[0] == 4
        assert db.execute("SELECT COUNT(*) FROM researchers").fetchone()[0] == 3
