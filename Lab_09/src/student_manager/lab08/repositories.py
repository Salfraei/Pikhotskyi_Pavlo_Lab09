"""Repositories: only this layer knows ORM persistence details."""
from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .dto import ExperimentInput, ResultStatistics
from .models import Experiment, Researcher


class ResearcherRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, name: str) -> Researcher:
        name = name.strip()
        if not name:
            raise ValueError("researcher name must be nonempty")
        researcher = Researcher(name=name)
        self.session.add(researcher)
        self.session.commit()
        self.session.refresh(researcher)
        return researcher

    def get(self, researcher_id: int) -> Researcher | None:
        return self.session.get(Researcher, researcher_id)

    def by_name(self, name: str) -> Researcher | None:
        return self.session.scalar(select(Researcher).where(Researcher.name == name))

    def list_all(self) -> list[Researcher]:
        return list(self.session.scalars(select(Researcher).order_by(Researcher.name)))

    def rename(self, researcher_id: int, new_name: str) -> Researcher | None:
        researcher = self.get(researcher_id)
        if researcher is None:
            return None
        new_name = new_name.strip()
        if not new_name:
            raise ValueError("researcher name must be nonempty")
        try:
            researcher.name = new_name
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        self.session.refresh(researcher)
        return researcher

    def delete(self, researcher_id: int) -> bool:
        researcher = self.get(researcher_id)
        if researcher is None:
            return False
        try:
            self.session.delete(researcher)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        return True


class ExperimentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def _researcher(self, name: str) -> Researcher:
        researcher = self.session.scalar(
            select(Researcher).where(Researcher.name == name.strip())
        )
        if researcher is None:
            researcher = Researcher(name=name.strip())
            self.session.add(researcher)
            self.session.flush()
        return researcher

    def insert(self, record: ExperimentInput, *, commit: bool = True) -> Experiment:
        researcher = self._researcher(record.researcher)
        experiment = Experiment(
            id=record.experiment_id,
            name=record.name.strip(),
            researcher_id=researcher.id,
            parameter=record.parameter.strip(),
            result=float(record.result),
            date=record.date,
            notes=record.notes,
        )
        self.session.add(experiment)
        try:
            self.session.flush()
            if commit:
                self.session.commit()
                self.session.refresh(experiment)
        except Exception:
            if commit:
                self.session.rollback()
            raise
        return experiment

    def get(self, experiment_id: int) -> Experiment | None:
        return self.session.get(Experiment, experiment_id)

    def list_all(self) -> list[Experiment]:
        return list(self.session.scalars(select(Experiment).order_by(Experiment.id)))

    def by_researcher(self, name: str) -> list[Experiment]:
        statement = (
            select(Experiment)
            .join(Experiment.researcher)
            .where(Researcher.name == name)
            .order_by(Experiment.date, Experiment.id)
        )
        return list(self.session.scalars(statement))

    def range_filter(self, minimum: float, maximum: float) -> list[Experiment]:
        if minimum > maximum:
            raise ValueError("minimum cannot exceed maximum")
        return list(
            self.session.scalars(
                select(Experiment)
                .where(Experiment.result.between(minimum, maximum))
                .order_by(Experiment.result, Experiment.id)
            )
        )

    def ordered_by_date(self, *, descending: bool = False) -> list[Experiment]:
        sort_key = Experiment.date.desc() if descending else Experiment.date.asc()
        return list(self.session.scalars(select(Experiment).order_by(sort_key, Experiment.id)))

    def summary(self, researcher: str | None = None) -> ResultStatistics:
        query = select(
            func.count(Experiment.id),
            func.avg(Experiment.result),
            func.min(Experiment.result),
            func.max(Experiment.result),
        )
        if researcher is not None:
            query = query.join(Experiment.researcher).where(Researcher.name == researcher)
        count, avg, smallest, largest = self.session.execute(query).one()
        return ResultStatistics(
            count=int(count),
            average=float(avg) if avg is not None else None,
            minimum=float(smallest) if smallest is not None else None,
            maximum=float(largest) if largest is not None else None,
        )

    def update(
        self,
        experiment_id: int,
        *,
        result: float | None = None,
        notes: str | None = None,
        name: str | None = None,
        date_value: date | None = None,
    ) -> Experiment | None:
        experiment = self.get(experiment_id)
        if experiment is None:
            return None
        if result is not None:
            from math import isfinite
            if not isfinite(float(result)) or abs(result) > 1e12:
                raise ValueError("invalid result")
            experiment.result = float(result)
        if name is not None:
            if not name.strip():
                raise ValueError("experiment name cannot be empty")
            experiment.name = name.strip()
        if notes is not None:
            experiment.notes = notes
        if date_value is not None:
            experiment.date = date_value
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        self.session.refresh(experiment)
        return experiment

    def delete(self, experiment_id: int) -> bool:
        experiment = self.get(experiment_id)
        if experiment is None:
            return False
        try:
            self.session.delete(experiment)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        return True
