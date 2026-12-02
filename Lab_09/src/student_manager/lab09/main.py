"""Main CLI of laboratory 9; Windows-safe multiprocessing entry point."""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from .analytics import generate_results, statistics_python, statistics_numpy
from .benchmark import (benchmark_statistics, benchmark_workers, benchmark_cpu,
                        benchmark_io, benchmark_cache, benchmark_profile, save_summary)
from .models import ExperimentResult, ExperimentSeries
from .parallel import safe_increment_example, raw_process_example


def demo() -> None:
    series = ExperimentSeries([
        ExperimentResult(1, "Дослід А", "Олена Коваль", "temperature", 22.5, date(2026, 11, 1)),
        ExperimentResult(2, "Дослід Б", "Олена Коваль", "temperature", 24.5, date(2026, 11, 2)),
        ExperimentResult(3, "Дослід В", "Тарас Мельник", "voltage", 4.9, date(2026, 11, 3)),
    ])
    print("ЛР №9 / варіант №15 — наукові експерименти")
    print("Записів:", len(series))
    print("Пошук Олена Коваль:", len(series.find_by_researcher("Олена Коваль")))
    print("Середнє/мін./макс.:", series.statistics())
    print("Діапазон 20..25:", len(series.filter_by_range(20.0, 25.0)))
    print("Lock counter (4 x 1000):", safe_increment_example())
    print("multiprocessing.Process (7²):", raw_process_example(7))
    values = generate_results(1000)
    print("Python and NumPy means:", round(statistics_python(values)["average"], 6),
          round(statistics_numpy(values)["average"], 6))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Lab 09: parallelism and optimization, variant 15")
    parser.add_argument("--mode", choices=("demo", "benchmark", "profile", "cache", "io", "all"), default="demo")
    parser.add_argument("--sizes", nargs="*", type=int, default=(10_000, 100_000, 1_000_000))
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--results", type=Path, default=Path("results"))
    args = parser.parse_args(argv)
    args.results.mkdir(parents=True, exist_ok=True)
    if args.mode in ("demo", "all"):
        demo()
    if args.mode in ("benchmark", "all"):
        rows = benchmark_statistics(args.results, tuple(args.sizes), args.repeats)
        for row in rows:
            print(f"{row['records']:>8}  {row['method']:<13} {row['median_s']:>10.5f} s  {row['speedup']}x")
        wr = benchmark_workers(args.results)
        cpu = benchmark_cpu(args.results)
        io = benchmark_io(args.results, Path("data") / "generated")
        cache = benchmark_cache(args.results)
        profile = benchmark_profile(args.results)
        save_summary(args.results, rows, wr, cpu, io, cache, profile)
        print(f"Результати benchmark: {args.results / 'performance_summary.json'}")
    if args.mode == "profile":
        print(benchmark_profile(args.results))
    if args.mode == "cache":
        print(benchmark_cache(args.results))
    if args.mode == "io":
        print(benchmark_io(args.results, Path("data") / "generated"))


if __name__ == "__main__":
    main()
