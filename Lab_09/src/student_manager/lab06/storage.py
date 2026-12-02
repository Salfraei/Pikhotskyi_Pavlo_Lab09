"""Реальний CSV → validation → JSON pipeline із потоковим вводом та атомарним записом."""
from __future__ import annotations
import csv
import json
import os
from dataclasses import dataclass
from datetime import date
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile
from collections.abc import Iterator, Iterable
from .exceptions import DataImportError, DataExportError, ValidationError
from .models import Researcher, Experiment, Measurement, ExperimentResult

FIELDS = ("experiment_id", "name", "researcher", "parameter", "value", "unit", "date")

@dataclass(slots=True)
class ImportStats:
    total: int = 0
    valid: int = 0
    invalid: int = 0

def read_csv(path: Path) -> Iterator[tuple[int, dict[str | None, str | list[str] | None]]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as source:
            rows = csv.DictReader(source)
            if rows.fieldnames is None or tuple(rows.fieldnames) != FIELDS:
                raise DataImportError("Невірний заголовок CSV")
            for row in rows:
                yield rows.line_num, row
    except (OSError, UnicodeError, csv.Error) as exc:
        raise DataImportError("Помилка читання CSV") from exc

def parse_row(row: dict, *, line: int, allowed_parameters: frozenset[str], allowed_units: frozenset[str]) -> ExperimentResult:
    if None in row:
        raise ValidationError("Зайві CSV колонки", field="csv", line=line)
    def required(field: str) -> str:
        value = row.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"Порожнє поле {field}", field=field, line=line)
        return value.strip()
    try:
        experiment_id = int(required("experiment_id"))
    except ValueError as exc:
        raise ValidationError("ID має бути цілим числом", field="experiment_id", line=line) from exc
    name, researcher = required("name"), required("researcher")
    parameter, unit = required("parameter"), required("unit")
    if parameter not in allowed_parameters:
        raise ValidationError("Недозволений параметр", field="parameter", line=line)
    if unit not in allowed_units:
        raise ValidationError("Недозволена одиниця", field="unit", line=line)
    try:
        value = float(required("value"))
    except ValueError as exc:
        raise ValidationError("Значення не є числом", field="value", line=line) from exc
    if not isfinite(value):
        raise ValidationError("Некінцеве значення", field="value", line=line)
    try:
        recorded = date.fromisoformat(required("date"))
    except ValueError as exc:
        raise ValidationError("Некоректна дата", field="date", line=line) from exc
    try:
        return ExperimentResult(Experiment(experiment_id, name, Researcher(researcher)),
                                Measurement(parameter, value, unit, recorded))
    except ValidationError as exc:
        raise ValidationError(str(exc), field=exc.field, line=line) from exc

def import_results(path: Path, *, allowed_parameters: frozenset[str], allowed_units: frozenset[str],
                   strict: bool, stats: ImportStats) -> Iterator[ExperimentResult]:
    for line, raw in read_csv(path):
        stats.total += 1
        try:
            result = parse_row(raw, line=line, allowed_parameters=allowed_parameters,
                               allowed_units=allowed_units)
        except ValidationError:
            stats.invalid += 1
            if strict:
                raise
        else:
            stats.valid += 1
            yield result

def export_json(records: Iterable[ExperimentResult], path: Path) -> int:
    """Атомарний streaming output: на помилці старий файл не пошкоджено."""
    temporary: Path | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                suffix=".tmp", delete=False) as file:
            temporary = Path(file.name)
            file.write("[\n")
            count = 0
            for record in records:
                if count:
                    file.write(",\n")
                json.dump(record.to_dict(), file, ensure_ascii=False, allow_nan=False)
                count += 1
            file.write("\n]\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
        return count
    except (OSError, TypeError, ValueError) as exc:
        raise DataExportError("Помилка атомарного JSON-експорту") from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
