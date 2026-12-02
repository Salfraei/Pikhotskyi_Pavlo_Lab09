"""Actual laboratory experiments; saved to CSV/JSON with measured values."""
from __future__ import annotations

import csv
import json
import math
from datetime import date
from pathlib import Path
from time import perf_counter
from typing import Callable

from .analytics import generate_results, statistics_python, statistics_numpy, score_sequential
from .io_data import generate_csv_files
from .models import ExperimentResult, ExperimentSeries
from .parallel import (statistics_threads, statistics_processes, score_threads,
                       score_processes, load_files_sequential, load_files_threads)
from .profiling import measure_repeated, memory_profile, profile_baseline, run_timeit


def _csv(path: Path, data: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def _close(actual: dict[str, float], expected: dict[str, float]) -> None:
    for key in expected:
        if not math.isclose(actual[key], expected[key], rel_tol=1e-7, abs_tol=1e-6):
            raise AssertionError(f"Mismatch {key}: {actual[key]} != {expected[key]}")


def benchmark_statistics(result_dir: Path, sizes: tuple[int, ...] = (10_000, 100_000, 1_000_000),
                         repeats: int = 3, workers: int = 4) -> list[dict[str, object]]:
    """Python baseline vs threads, processes, NumPy for 3 dataset scales."""
    methods: dict[str, Callable[[list[float]], dict[str, float]]] = {
        "Python loops": statistics_python,
        "ThreadPool": lambda xs: statistics_threads(xs, workers),
        "ProcessPool": lambda xs: statistics_processes(xs, workers),
        "NumPy": statistics_numpy,
    }
    rows: list[dict[str, object]] = []
    for n in sizes:
        values = generate_results(n)
        reference = statistics_python(values)
        timings: dict[str, float] = {}
        for name, function in methods.items():
            median, raw, result = measure_repeated(lambda f=function: f(values), repeats)
            _close(result, reference)
            timings[name] = median
            rows.append({"experiment": "statistics", "method": name, "records": n,
                         "workers": workers if "Pool" in name else 1,
                         "median_s": round(median, 8), "min_s": round(min(raw), 8),
                         "max_s": round(max(raw), 8), "speedup": None,
                         "verified": True})
        baseline = timings["Python loops"]
        for row in rows:
            if row["records"] == n:
                row["speedup"] = round(baseline / float(row["median_s"]), 3) if row["median_s"] else None
    _csv(result_dir / "benchmark_results.csv", rows)
    return rows


def benchmark_workers(result_dir: Path, workers: tuple[int, ...] = (1, 2, 4, 8),
                      count: int = 100_000, repeats: int = 2) -> list[dict[str, object]]:
    values = generate_results(count)
    baseline = statistics_python(values)
    rows: list[dict[str, object]] = []
    for method, func in (("ThreadPool", statistics_threads), ("ProcessPool", statistics_processes)):
        for number in workers:
            median, raw, actual = measure_repeated(lambda f=func, n=number: f(values, n), repeats)
            _close(actual, baseline)
            rows.append({"experiment": "worker_scaling", "method": method, "records": count,
                         "workers": number, "median_s": round(median, 8),
                         "min_s": round(min(raw), 8), "max_s": round(max(raw), 8),
                         "speedup": None, "verified": True})
    _csv(result_dir / "worker_scaling.csv", rows)
    return rows


def benchmark_cpu(result_dir: Path, count: int = 6000, iterations: int = 80,
                  repeats: int = 2, workers: tuple[int, ...] = (1, 2, 4, 8)) -> list[dict[str, object]]:
    values = generate_results(count)
    expected = score_sequential(values, iterations)
    methods: dict[str, Callable[[int], list[float]]] = {
        "Sequential": lambda _w: score_sequential(values, iterations),
        "ThreadPool": lambda w: score_threads(values, w, iterations),
        "ProcessPool": lambda w: score_processes(values, w, iterations),
    }
    rows: list[dict[str, object]] = []
    for name in methods:
        sizes = (1,) if name == "Sequential" else workers
        for w in sizes:
            median, raw, actual = measure_repeated(lambda f=methods[name], x=w: f(x), repeats)
            if len(actual) != len(expected) or any(not math.isclose(a, b, rel_tol=1e-12) for a, b in zip(actual, expected)):
                raise AssertionError("CPU optimized scores are not equal to baseline")
            rows.append({"experiment": "cpu_bound", "method": name, "records": count,
                         "workers": w, "median_s": round(median, 8),
                         "min_s": round(min(raw), 8), "max_s": round(max(raw), 8),
                         "speedup": None, "verified": True})
    base = float(rows[0]["median_s"])
    for row in rows:
        row["speedup"] = round(base / float(row["median_s"]), 3)
    _csv(result_dir / "cpu_worker_scaling.csv", rows)
    return rows


def benchmark_io(result_dir: Path, input_dir: Path, repeats: int = 3) -> list[dict[str, object]]:
    files = generate_csv_files(input_dir, file_count=8, rows_per_file=3000)
    baseline = load_files_sequential(files)
    rows: list[dict[str, object]] = []
    for name, operation in (("Sequential I/O", lambda: load_files_sequential(files)),
                            ("ThreadPool I/O", lambda: load_files_threads(files, 4))):
        median, elapsed, actual = measure_repeated(operation, repeats)
        if len(actual) != len(baseline) or any(not math.isclose(x[1], y[1], abs_tol=1e-7) or x[0] != y[0]
                                                    for x, y in zip(actual, baseline)):
            raise AssertionError("CSV file reading results differ")
        rows.append({"method": name, "files": len(files), "records": sum(x[0] for x in actual),
                     "median_s": round(median, 8), "min_s": round(min(elapsed), 8),
                     "max_s": round(max(elapsed), 8)})
    _csv(result_dir / "io_benchmark.csv", rows)
    return rows


def benchmark_cache(result_dir: Path) -> dict[str, object]:
    values = generate_results(5000)
    series = ExperimentSeries(ExperimentResult(i+1, f"Зразок {i+1}",
                        "Олена Коваль" if i % 2 == 0 else "Тарас Мельник",
                        "temperature", x, date(2026, 11, 20)) for i, x in enumerate(values))
    start = perf_counter()
    first = series.statistics("Олена Коваль")
    cold_s = perf_counter() - start
    start = perf_counter()
    second = series.statistics("Олена Коваль")
    warm_s = perf_counter() - start
    assert first == second and series.cache_hits >= 1
    old_version = series.version
    series.update_result(1, 999.0)
    updated = series.statistics("Олена Коваль")
    assert updated["average"] != first["average"] and series.version > old_version
    summary = {"cold_s": cold_s, "warm_s": warm_s, "hits": series.cache_hits,
               "misses": series.cache_misses, "version_before": old_version,
               "version_after": series.version, "old_average": first["average"],
               "new_average": updated["average"], "invalidated": True}
    result_dir.mkdir(parents=True, exist_ok=True)
    (result_dir / "cache_benchmark.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def benchmark_profile(result_dir: Path) -> dict[str, object]:
    values = generate_results(100_000)
    meta = profile_baseline(values, result_dir / "cprofile_top20.txt")
    _, peak_python = memory_profile(lambda: statistics_python(values))
    _, peak_numpy = memory_profile(lambda: statistics_numpy(values))
    timing = {"timeit_python_s": run_timeit(lambda: statistics_python(values), number=5),
              "timeit_numpy_s": run_timeit(lambda: statistics_numpy(values), number=5)}
    data = {**meta, **timing, "python_peak_mib": peak_python, "numpy_peak_mib": peak_numpy}
    (result_dir / "profiling_summary.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return data


def save_summary(result_dir: Path, statistics_rows: list[dict[str, object]],
                 workers_rows: list[dict[str, object]], cpu_rows: list[dict[str, object]],
                 io_rows: list[dict[str, object]], cache: dict[str, object],
                 profiling: dict[str, object]) -> None:
    summary = {"variant": 15, "domain": "scientific experiments", "statistics": statistics_rows,
               "worker_scaling": workers_rows, "cpu_bound": cpu_rows,
               "io_bound": io_rows, "cache": cache, "profiling": profiling}
    (result_dir / "performance_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
