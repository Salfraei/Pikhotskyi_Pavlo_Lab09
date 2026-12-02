"""Валідація й перетворення зовнішніх CSV-даних в ExperimentRecord."""
from __future__ import annotations
from datetime import date
from math import isfinite
from student_manager.lab05.exceptions import RecordValidationError
from student_manager.lab05.models import ExperimentRecord

def parse_record(row: dict[str | None, str | list[str] | None], *, line_number: int,
                 allowed_parameters: frozenset[str]) -> ExperimentRecord:
    if None in row:
        raise RecordValidationError("Зайві CSV-колонки", line_number=line_number, field="csv")
    def required_text(field: str) -> str:
        value = row.get(field)
        if not isinstance(value, str) or not value.strip():
            raise RecordValidationError(f"Порожнє або відсутнє поле {field}",
                                        line_number=line_number, field=field)
        return value.strip()
    raw_id = required_text("experiment_id")
    try:
        number = int(raw_id)
    except ValueError as error:
        raise RecordValidationError("experiment_id має бути числом", line_number=line_number,
                                    field="experiment_id") from error
    if number <= 0:
        raise RecordValidationError("experiment_id має бути додатним", line_number=line_number,
                                    field="experiment_id")
    name = required_text("name")
    researcher = required_text("researcher")
    parameter = required_text("parameter")
    if parameter not in allowed_parameters:
        raise RecordValidationError("Параметр відсутній у дозволеному переліку", line_number=line_number,
                                    field="parameter")
    raw_result = required_text("result")
    try:
        result = float(raw_result)
    except ValueError as error:
        raise RecordValidationError("result повинен бути числом", line_number=line_number,
                                    field="result") from error
    if not isfinite(result):
        raise RecordValidationError("result повинен бути скінченним числом",
                                    line_number=line_number, field="result")
    raw_date = required_text("date")
    try:
        recorded_on = date.fromisoformat(raw_date)
    except ValueError as error:
        raise RecordValidationError("Дата повинна відповідати ISO 8601 YYYY-MM-DD",
                                    line_number=line_number, field="date") from error
    return ExperimentRecord(number, name, researcher, parameter, result, recorded_on)
