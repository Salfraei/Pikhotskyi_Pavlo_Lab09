"""cProfile, tracemalloc and repeatable timings."""
from __future__ import annotations

import cProfile
import io
import pstats
import statistics
import timeit
import tracemalloc
from collections.abc import Callable
from pathlib import Path
from time import perf_counter
from typing import TypeVar

from .analytics import statistics_python

T = TypeVar("T")


def measure_repeated(action: Callable[[], T], repeats: int = 3) -> tuple[float, list[float], T]:
    if repeats <= 0:
        raise ValueError("repeats must be positive")
    elapsed = []
    last: T | None = None
    for _ in range(repeats):
        start = perf_counter()
        last = action()
        elapsed.append(perf_counter() - start)
    assert last is not None
    return statistics.median(elapsed), elapsed, last


def profile_baseline(values: list[float], output_path: Path) -> dict[str, float | str]:
    profiler = cProfile.Profile()
    profiler.enable()
    result = statistics_python(values)
    profiler.disable()
    rendered = io.StringIO()
    pstats.Stats(profiler, stream=rendered).sort_stats("cumulative").print_stats(20)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered.getvalue(), encoding="utf-8")
    stats = pstats.Stats(profiler)
    candidates = [(fn, vals) for fn, vals in stats.stats.items() if fn[2] == "statistics_python"]
    if candidates:
        _, (cc, nc, total, cumulative, _) = candidates[0]
    else:
        cc = nc = 0
        total = cumulative = 0.0
    return {"mean": result["average"], "ncalls": nc, "tottime": total,
            "cumtime": cumulative, "profile_path": str(output_path)}


def memory_profile(action: Callable[[], object]) -> tuple[object, float]:
    tracemalloc.start()
    try:
        result = action()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, peak / (1024 * 1024)


def run_timeit(action: Callable[[], object], number: int = 10) -> float:
    return timeit.timeit(action, number=number) / number
