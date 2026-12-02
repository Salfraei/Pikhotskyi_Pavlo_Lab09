"""Поетапне читання без read() / list() великих файлів."""
import csv
from collections.abc import Iterable, Iterator
from pathlib import Path

FIELDS = ("experiment_id", "name", "researcher", "parameter", "result", "date")


def read_lines(path: Path) -> Iterator[str]:
    """yield from делегує ітерацію відкритому CSV файлу."""
    with path.open('r', encoding='utf-8-sig', newline='') as handle:
        yield from handle


def parse_csv_rows(lines: Iterable[str]) -> Iterator[dict[str, str | None]]:
    """csv.DictReader читає лише рядки, які потрібні споживачу."""
    reader = csv.DictReader(lines)
    if reader.fieldnames is None or tuple(reader.fieldnames) != FIELDS:
        raise ValueError('CSV must have header: ' + ','.join(FIELDS))
    yield from reader


def read_many(paths: Iterable[Path]) -> Iterator[dict[str, str | None]]:
    """Кілька CSV послідовно; кожний файл закривається при завершенні."""
    from itertools import chain
    sources = (parse_csv_rows(read_lines(path)) for path in paths)
    yield from chain.from_iterable(sources)
