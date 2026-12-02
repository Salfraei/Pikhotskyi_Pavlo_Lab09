"""Статистика і сусідні різниці для потоку експериментів."""
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from itertools import pairwise
from student_manager.lab03.models import Experiment


@dataclass(slots=True)
class Summary:
    count: int = 0
    total: float = 0.0
    minimum: float | None = None
    maximum: float | None = None
    min_id: int | None = None
    max_id: int | None = None
    by_researcher: Counter[str] = field(default_factory=Counter)

    @property
    def average(self) -> float:
        return self.total / self.count if self.count else 0.0


def summarize(records: Iterable[Experiment]) -> Summary:
    s = Summary()
    for item in records:
        s.count += 1
        s.total += item.result
        s.by_researcher[item.researcher] += 1
        if s.minimum is None or item.result < s.minimum:
            s.minimum = item.result
            s.min_id = item.experiment_id
        if s.maximum is None or item.result > s.maximum:
            s.maximum = item.result
            s.max_id = item.experiment_id
    return s


def pairwise_differences(records: Iterable[Experiment]) -> Iterator[tuple[int, int, float]]:
    for left, right in pairwise(records):
        yield (left.experiment_id, right.experiment_id, right.result - left.result)


def result_expression(records: Iterable[Experiment]) -> Iterator[float]:
    return (record.result for record in records)
