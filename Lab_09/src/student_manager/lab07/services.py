"""Application services; the transaction is one atomic unit of work."""
from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy.orm import Session

from .dto import ExperimentInput, ResultStatistics
from .models import Experiment
from .repositories import ExperimentRepository


class ExperimentService:
    def __init__(self, repository: ExperimentRepository) -> None:
        self.repository = repository

    def register(self, record: ExperimentInput) -> Experiment:
        return self.repository.insert(record)

    def find_by_researcher(self, name: str) -> list[Experiment]:
        return self.repository.by_researcher(name)

    def between(self, minimum: float, maximum: float) -> list[Experiment]:
        return self.repository.range_filter(minimum, maximum)

    def statistics(self, researcher: str | None = None) -> ResultStatistics:
        return self.repository.summary(researcher)

    def add_series(self, records: Iterable[ExperimentInput]) -> list[Experiment]:
        """Flush each row, then commit once. On any error roll everything back."""
        session: Session = self.repository.session
        inserted: list[Experiment] = []
        try:
            for record in records:
                inserted.append(self.repository.insert(record, commit=False))
            session.commit()
        except Exception:
            session.rollback()
            raise
        return inserted
