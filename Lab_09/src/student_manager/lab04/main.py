"""CLI лабораторної роботи №4: python -m student_manager.lab04.main."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from student_manager.lab04.analytics import (
    BasicAnalysisStrategy, RangeAnalysisStrategy,
)
from student_manager.lab04.dto import ExperimentPayload, experiment_from_payload
from student_manager.lab04.exporters import ConsoleNotifier, CsvExporter
from student_manager.lab04.models import (
    Experiment, ExperimentSeries, Measurement, Researcher,
)
from student_manager.lab04.repositories import InMemoryRepository
from student_manager.lab04.services import ExperimentService
from student_manager.lab04.value_objects import MeasurementValue, ResultRange


def build_demo() -> ExperimentService:
    repository: InMemoryRepository[Experiment] = InMemoryRepository()
    service = ExperimentService(
        repository, BasicAnalysisStrategy(), CsvExporter(), ConsoleNotifier()
    )

    researcher_one = Researcher(1, "Іваненко Олена")
    researcher_two = Researcher(2, "Петренко Андрій")
    experiments = (
        ExperimentSeries(101, "Дослід температури", researcher_one, "T-2026"),
        Experiment(102, "Порівняння напруги", researcher_two),
        experiment_from_payload(
            ExperimentPayload(
                id=103,
                name="Контрольний тест",
                researcher_id=1,
                researcher_name="Іваненко Олена",
            )
        ),
    )
    for experiment in experiments:
        service.register(experiment)

    for value in (21.4, 22.1, 23.3, 22.8):
        service.add_result(
            101,
            Measurement(
                101, "temperature", MeasurementValue(value, "C"),
                date(2026, 11, 11),
            ),
        )
    for value in (4.7, 5.1, 5.0):
        service.add_result(
            102,
            Measurement(
                102, "voltage", MeasurementValue(value, "V"),
                date(2026, 11, 11),
            ),
        )
    return service


def main() -> None:
    parser = argparse.ArgumentParser(
        description="ООП-модель наукових експериментів, ЛР №4"
    )
    parser.add_argument("--researcher", default="Іваненко")
    parser.add_argument("--min-result", type=float, default=20.0)
    parser.add_argument("--max-result", type=float, default=25.0)
    parser.add_argument("--export", type=Path, default=None)
    args = parser.parse_args()

    bounds = ResultRange(args.min_result, args.max_result)
    service = build_demo()
    report = service.report()
    print("\nЛАБОРАТОРНА №4 — ПРОФЕСІЙНЕ ООП І ТИПІЗАЦІЯ")
    print("Звіт за експериментами:")
    for result in report:
        if result.average is None:
            print(f"  #{result.experiment_id}: {result.name} | вимірювань: 0")
        else:
            assert result.minimum is not None and result.maximum is not None
            print(
                f"  #{result.experiment_id}: {result.name} | n={result.count} "
                f"| середнє={result.average:.2f} "
                f"| min={result.minimum:.2f} | max={result.maximum:.2f}"
            )
    print(
        f"Пошук дослідника «{args.researcher}»: "
        f"{[x.name for x in service.by_researcher(args.researcher)]}"
    )
    print(
        f"Вимірювання у діапазоні [{bounds.minimum}; {bounds.maximum}]: "
        f"{len(service.measurements_in_range(bounds))}"
    )
    focused = RangeAnalysisStrategy(bounds).analyze(
        service.by_researcher("Іваненко")[0]
    )
    print(
        f"Стратегія фільтрації: {focused.count} значень, "
        f"середнє={focused.average}"
    )
    if args.export is not None:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        args.export.write_text(service.export(report), encoding="utf-8-sig")
        print(f"CSV експортовано: {args.export}")
    print("Перевірка Protocol: експортер формує CSV із", len(report), "записів")


if __name__ == "__main__":
    main()
