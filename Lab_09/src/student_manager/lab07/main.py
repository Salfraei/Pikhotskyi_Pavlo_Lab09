"""CLI demonstration of DB-API, ORM, repositories, transactions and migrations."""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import select

from .database import make_engine, session_factory
from .dbapi import find_by_researcher, find_by_result_range
from .dto import ExperimentInput
from .models import Experiment, Researcher
from .repositories import ExperimentRepository, ResearcherRepository
from .services import ExperimentService

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB = PROJECT_ROOT / "data" / "experiments.sqlite3"


def apply_migrations(path: Path) -> None:
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    # sqlalchemy.url is a DB URL, not a string-formatted SQL query.
    config.set_main_option("sqlalchemy.url", f"sqlite:///{path.resolve().as_posix()}")
    command.upgrade(config, "head")


def sample_records() -> list[ExperimentInput]:
    return [
        ExperimentInput("Температура зразка A", "Олена Коваль", "temperature", 24.8, date(2026, 10, 1), "Калібрування"),
        ExperimentInput("Температура зразка B", "Олена Коваль", "temperature", 27.2, date(2026, 10, 3)),
        ExperimentInput("Тиск камери", "Ігор Мельник", "pressure", 103.5, date(2026, 10, 2)),
        ExperimentInput("Оптична густина", "Ірина Бондар", "density", 0.62, date(2026, 10, 5)),
    ]


def demo(path: Path, *, reset: bool = False) -> None:
    path = path.expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    if reset:
        path.unlink(missing_ok=True)
    apply_migrations(path)
    engine = make_engine(path)
    try:
        factory = session_factory(engine)
        with factory() as session:
            repo = ExperimentRepository(session)
            service = ExperimentService(repo)
            if not repo.list_all():
                service.add_series(sample_records())
            print("ЛР №7 — варіант №15: результати наукових експериментів")
            print(f"База даних: {path}")
            print("Дослідники:", ", ".join(r.name for r in ResearcherRepository(session).list_all()))
            print("Експерименти (за датою):")
            for item in repo.ordered_by_date():
                print(f"  #{item.id}: {item.date} | {item.name} | {item.result:g} | {item.researcher.name}")
            summary = service.statistics()
            print(f"Статистика: count={summary.count}, avg={summary.average:.3f}, min={summary.minimum:g}, max={summary.maximum:g}")
            print("SQLAlchemy: експериментів Олени Коваль:", len(service.find_by_researcher("Олена Коваль")))
            print("SQLAlchemy: результат у діапазоні [20; 30]:", len(service.between(20, 30)))
            before = session.scalar(select(Researcher).where(Researcher.name == "Тестовий дослідник"))
            assert before is None
            try:
                service.add_series([
                    ExperimentInput("Тимчасовий", "Тестовий дослідник", "temperature", 23.0, date(2026, 10, 6)),
                    ExperimentInput("Дублікат ключа", "Тестовий дослідник", "pressure", 55.0, date(2026, 10, 7), experiment_id=1),
                ])
            except Exception as error:
                print(f"Rollback підтверджено: {type(error).__name__}")
            print("Записів після rollback:", repo.summary().count)
        print("DB-API, researcher=Олена Коваль:", len(find_by_researcher(path, "Олена Коваль")))
        print("DB-API, range=[20; 30]:", len(find_by_result_range(path, 20, 30)))
        print("Міграція Alembic: 0002_notes (додано колонку notes)")
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Lab 07: SQLite/SQLAlchemy, variant 15")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite database path")
    parser.add_argument("--reset", action="store_true", help="Recreate demonstration database")
    options = parser.parse_args()
    demo(options.db, reset=options.reset)


if __name__ == "__main__":
    main()
