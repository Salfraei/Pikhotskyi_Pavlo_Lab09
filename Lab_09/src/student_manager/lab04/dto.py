"""Зовнішній TypedDict payload не змішується з domain entity."""

from typing import TypedDict

from student_manager.lab04.models import Experiment, Researcher


class ExperimentPayload(TypedDict):
    id: int
    name: str
    researcher_id: int
    researcher_name: str


def experiment_from_payload(data: ExperimentPayload) -> Experiment:
    researcher = Researcher(data["researcher_id"], data["researcher_name"])
    return Experiment(data["id"], data["name"], researcher)
