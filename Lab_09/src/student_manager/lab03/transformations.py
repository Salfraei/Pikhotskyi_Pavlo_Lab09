"""Ледача нормалізація текстових полів без зміни виміряного результату."""
from collections.abc import Iterable, Iterator
from dataclasses import replace
from student_manager.lab03.models import Experiment


def normalize_records(records: Iterable[Experiment]) -> Iterator[Experiment]:
    for item in records:
        yield replace(
            item,
            name=' '.join(item.name.split()),
            researcher=' '.join(item.researcher.split()),
            parameter=' '.join(item.parameter.split()).upper(),
        )
