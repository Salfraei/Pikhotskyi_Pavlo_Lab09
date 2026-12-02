"""Точка входу ЛР №5. Запуск: python -m student_manager.lab05.main."""
from __future__ import annotations
import argparse
import logging
from pathlib import Path
from student_manager.lab05.benchmark import generate_csv, run_benchmark
from student_manager.lab05.config import AppConfig, load_config
from student_manager.lab05.exceptions import ApplicationError, RecordValidationError
from student_manager.lab05.logging_config import configure_logging
from student_manager.lab05.services import run_pipeline


def run_policy_experiment(directory: Path) -> None:
    """1000 valid / 10 invalid; strict зупиняється, tolerant пропускає некоректні."""
    path = directory / "policy_1010.csv"
    generate_csv(path, 1_000, invalid_count=10)
    logger = logging.getLogger("student_manager.lab05.policies")
    logger.setLevel(logging.CRITICAL)
    logger.addHandler(logging.NullHandler())
    for mode in (False, True):
        config = AppConfig(path, directory / ("tolerant.json" if mode else "strict.json"),
                           frozenset(("temperature", "voltage", "pressure")),
                           skip_invalid=mode, log_level="CRITICAL", log_path=directory / "policy.log")
        try:
            stats = run_pipeline(config, logger)
        except RecordValidationError as error:
            print(f"STRICT: зупинка на рядку {error.line_number} (field={error.field}); output не створено")
        else:
            print(f"TOLERANT: total={stats.total}, valid={stats.valid}, "
                  f"invalid={stats.invalid}, exported={stats.exported}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Лабораторна №5: CSV/JSON/YAML, обробка помилок")
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    parser.add_argument("--mode", choices=("demo", "benchmark", "policies"), default="demo")
    parser.add_argument("--benchmark-dir", type=Path, default=Path("results/lab05_benchmark"))
    parser.add_argument("--sizes", type=int, nargs="+", default=[10_000, 100_000, 500_000])
    args = parser.parse_args()
    print("ЛАБОРАТОРНА РОБОТА №5 / ВАРІАНТ №15")
    if args.mode == "benchmark":
        try:
            rows = run_benchmark(args.benchmark_dir, tuple(args.sizes))
        except (ValueError, OSError) as error:
            print(f"Помилка benchmark: {error}")
            return 1
        print("Records | Eager(s) | Streaming(s) | Eager(MiB) | Streaming(MiB)")
        for r in rows:
            print(f"{r.records:>7} | {r.eager_time:>8.3f} | {r.lazy_time:>12.3f} | "
                  f"{r.eager_peak_mb:>10.2f} | {r.lazy_peak_mb:>14.2f}")
        return 0
    if args.mode == "policies":
        run_policy_experiment(args.benchmark_dir)
        return 0
    try:
        config = load_config(args.config)
        logger = configure_logging(config.log_level, config.log_path)
        stats = run_pipeline(config, logger)
    except ApplicationError as error:
        print(f"Контрольована помилка: {error}")
        return 1
    except OSError as error:
        print(f"Файлова помилка: {error}")
        return 1
    print(f"Оброблено={stats.total}; коректних={stats.valid}; "
          f"некоректних={stats.invalid}; експортовано={stats.exported}")
    print(f"Файл результату: {config.output_path}")
    print(f"Лог: {config.log_path}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
