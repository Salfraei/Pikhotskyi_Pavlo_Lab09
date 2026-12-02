"""CLI для демонстрації ЛР №6, варіанта №15."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from .config import load_config
from .exceptions import LabError
from .services import ExperimentRepository, ExperimentService, TextReporter
from .storage import ImportStats, import_results, export_json

def main() -> int:
    parser = argparse.ArgumentParser(description="ЛР №6: pytest та наукові експерименти")
    parser.add_argument("--config", type=Path, default=Path("config_lab06.yaml"))
    args = parser.parse_args()
    try:
        config = load_config(args.config)
        stats = ImportStats()
        repository = ExperimentRepository()
        service = ExperimentService(repository, TextReporter())
        source = import_results(config.input_path, allowed_parameters=config.allowed_parameters,
                                allowed_units=config.allowed_units, strict=config.strict, stats=stats)
        service.add_many(source)
        exported = export_json(repository.all(), config.output_path)
    except (LabError, OSError) as exc:
        print(f"Помилка обробки: {exc}")
        return 1
    print("ЛАБОРАТОРНА РОБОТА №6 / ВАРІАНТ №15")
    print(f"Усього: {stats.total}; коректних: {stats.valid}; некоректних: {stats.invalid}; експортовано: {exported}")
    print(f"Статистика: {json.dumps(service.summarize(), ensure_ascii=False)}")
    print(f"Статистика за параметрами: {json.dumps(service.statistics_by_parameter(), ensure_ascii=False)}")
    print(f"Вихідний JSON: {config.output_path}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
