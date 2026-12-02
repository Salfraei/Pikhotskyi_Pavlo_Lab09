"""Виправлені варіанти трьох помилок типів із broken_types.py."""

from student_manager.lab04.dto import ExperimentPayload
from student_manager.lab04.models import Experiment, Researcher
from student_manager.lab04.repositories import InMemoryRepository


correct_payload: ExperimentPayload = {
    "id": 101,
    "name": "Тест",
    "researcher_id": 1,
    "researcher_name": "Іваненко Олена",
}
correct_experiment = Experiment(101, "Дослід", Researcher(1, "Іваненко"))
repository: InMemoryRepository[Experiment] = InMemoryRepository()
repository.add(correct_experiment)
