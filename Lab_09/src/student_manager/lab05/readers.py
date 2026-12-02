"""Генератор читання великого CSV без матеріалізації всіх записів."""
from __future__ import annotations
import csv
from collections.abc import Iterator
from pathlib import Path
from student_manager.lab05.exceptions import DataImportError

FIELDS = ("experiment_id", "name", "researcher", "parameter", "result", "date")

def read_csv_rows(path: Path) -> Iterator[tuple[int, dict[str | None, str | list[str] | None]]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames is None or tuple(reader.fieldnames) != FIELDS:
                raise DataImportError("Заголовок CSV не відповідає схемі: " + ",".join(FIELDS))
            for row in reader:
                yield reader.line_num, row
    except (OSError, UnicodeError, csv.Error) as error:
        raise DataImportError(f"Не вдалося прочитати CSV: {path}") from error
