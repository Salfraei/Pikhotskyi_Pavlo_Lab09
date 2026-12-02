"""Перевірка, очищення та фільтрація експериментальних записів."""
from collections.abc import Iterable, Iterator
from datetime import date
from math import isfinite
from student_manager.lab03.models import Experiment, ValidationCounts


def clean_rows(rows: Iterable[dict[str, str | None]]) -> Iterator[dict[str, str]]:
    for row in rows:
        yield {key: (value.strip() if isinstance(value, str) else '')
               for key, value in row.items() if key is not None}


def validate_records(rows: Iterable[dict[str, str]], counts: ValidationCounts | None = None) -> Iterator[Experiment]:
    for row in rows:
        if counts is not None:
            counts.total += 1
        try:
            item = Experiment(
                experiment_id=int(row['experiment_id']),
                name=row['name'],
                researcher=row['researcher'],
                parameter=row['parameter'],
                result=float(row['result']),
                date=date.fromisoformat(row['date']),
            )
            if item.experiment_id <= 0 or not item.name or not item.researcher or not item.parameter or not isfinite(item.result):
                raise ValueError('Invalid experiment fields')
        except (ValueError, TypeError, KeyError, OverflowError):
            if counts is not None:
                counts.invalid += 1
            continue
        if counts is not None:
            counts.valid += 1
        yield item


def filter_records(
    records: Iterable[Experiment],
    researcher: str | None = None,
    minimum: float | None = None,
    maximum: float | None = None,
) -> Iterator[Experiment]:
    if minimum is not None and maximum is not None and minimum > maximum:
        raise ValueError('minimum cannot exceed maximum')
    researcher_key = researcher.strip().casefold() if researcher else None
    for record in records:
        if researcher_key and record.researcher.casefold() != researcher_key:
            continue
        if minimum is not None and record.result < minimum:
            continue
        if maximum is not None and record.result > maximum:
            continue
        yield record
