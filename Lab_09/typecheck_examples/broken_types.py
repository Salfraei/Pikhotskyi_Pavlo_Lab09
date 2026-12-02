"""Навмисні статичні помилки. НЕ запускати як програму; перевірити mypy.

Команда: python -m mypy --strict typecheck_examples/broken_types.py
"""

from student_manager.lab04.dto import ExperimentPayload
from student_manager.lab04.models import Experiment, Researcher
from student_manager.lab04.repositories import InMemoryRepository


wrong_payload: ExperimentPayload = {
    "id": "101",  # mypy: очікується int, передано str
    "name": "Тест",
    "researcher_id": 1,
    "researcher_name": "Іваненко Олена",
}
wrong_researcher = Experiment(101, "Дослід", "Іваненко")  # має бути Researcher
repository: InMemoryRepository[Experiment] = InMemoryRepository()
repository.add(Researcher(2, "Коваль Петро"))  # має бути Experiment
