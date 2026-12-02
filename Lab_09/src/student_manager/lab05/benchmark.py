"""Повторювані вимірювання швидкості та tracemalloc: eager проти streaming."""
from __future__ import annotations
import csv
from dataclasses import dataclass
import gc
from pathlib import Path
from time import perf_counter
import tracemalloc
from collections.abc import Callable

@dataclass(frozen=True, slots=True)
class BenchmarkRow:
    records: int
    eager_time: float
    lazy_time: float
    eager_peak_mb: float
    lazy_peak_mb: float


def generate_csv(path: Path, count: int, *, invalid_count: int = 0) -> None:
    if count <= 0 or invalid_count < 0:
        raise ValueError("Некоректний розмір набору")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("experiment_id", "name", "researcher", "parameter", "result", "date"))
        for number in range(1, count + 1):
            writer.writerow((number, f"Exp {number}", f"Researcher {number % 7}",
                             ("temperature", "voltage", "pressure")[number % 3],
                             f"{20 + (number % 113) / 10:.1f}", "2026-11-20"))
        for number in range(invalid_count):
            writer.writerow((count + number + 1, "Broken", "Researcher", "temperature",
                             "error", "2026-11-20"))


def eager_count(path: Path) -> int:
    with path.open("r", encoding="utf-8", newline="") as file:
        records = list(csv.DictReader(file))
        return sum(1 for _ in records)


def streaming_count(path: Path) -> int:
    with path.open("r", encoding="utf-8", newline="") as file:
        return sum(1 for _ in csv.DictReader(file))


def _measure(function: Callable[[Path], int], path: Path, expected: int) -> tuple[float, float]:
    gc.collect()
    tracemalloc.start()
    start = perf_counter()
    try:
        count = function(path)
        duration = perf_counter() - start
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert count == expected
    return duration, peak / (1024 ** 2)


def run_benchmark(directory: Path, sizes: tuple[int, ...] = (10_000, 100_000, 500_000)) -> list[BenchmarkRow]:
    results: list[BenchmarkRow] = []
    for size in sizes:
        path = directory / f"benchmark_{size}.csv"
        generate_csv(path, size)
        eager_time, eager_peak = _measure(eager_count, path, size)
        lazy_time, lazy_peak = _measure(streaming_count, path, size)
        results.append(BenchmarkRow(size, eager_time, lazy_time, eager_peak, lazy_peak))
    return results
