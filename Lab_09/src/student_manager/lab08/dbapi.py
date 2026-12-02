"""Direct sqlite3 DB-API examples with positional parameters (not string interpolation)."""
from __future__ import annotations

import sqlite3
from pathlib import Path


def _open_connection(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(str(path))
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def find_by_researcher(path: Path, researcher_name: str) -> list[tuple[int, str, float]]:
    connection = _open_connection(path)
    try:
        cursor = connection.execute(
            """SELECT e.id, e.name, e.result
               FROM experiments AS e JOIN researchers AS r ON r.id = e.researcher_id
               WHERE r.name = ? ORDER BY e.date ASC, e.id ASC""",
            (researcher_name,),
        )
        return [(int(row[0]), str(row[1]), float(row[2])) for row in cursor.fetchall()]
    finally:
        connection.close()


def find_by_result_range(path: Path, minimum: float, maximum: float) -> list[tuple[int, float]]:
    if minimum > maximum:
        raise ValueError("invalid range")
    connection = _open_connection(path)
    try:
        cursor = connection.execute(
            "SELECT id, result FROM experiments WHERE result BETWEEN ? AND ? ORDER BY result, id",
            (minimum, maximum),
        )
        return [(int(row[0]), float(row[1])) for row in cursor.fetchall()]
    finally:
        connection.close()
