"""FastAPI + synchronous SQLAlchemy through FastAPI's thread pool.

Separate ASGITransport-based HTTPX tasks make the asynchronous portion testable
without any real external network dependency.
"""
from __future__ import annotations

import asyncio
import os
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Literal

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import make_engine, session_factory
from .dto import ExperimentInput
from .external_api import fetch_many_statistics
from .models import Base, Experiment, Researcher
from .repositories import ExperimentRepository, ResearcherRepository
from .schemas import (
    ExperimentCreate, ExperimentResponse, ExperimentUpdate, ResearcherBatchRequest,
    ResearcherCreate, ResearcherResponse, ResearcherStatistics, StatisticsResponse,
)
from .services import ExperimentService

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB = PROJECT_ROOT / "data" / "experiments.sqlite3"


def to_experiment_response(item: Experiment) -> ExperimentResponse:
    return ExperimentResponse(
        id=item.id, name=item.name, researcher_id=item.researcher_id,
        researcher=item.researcher.name, parameter=item.parameter, result=item.result,
        date=item.date, notes=item.notes,
    )


def create_app(db_path: Path | None = None) -> FastAPI:
    chosen = db_path if db_path is not None else Path(os.environ.get("LAB08_DB_PATH", str(DEFAULT_DB)))
    engine = make_engine(chosen)
    Base.metadata.create_all(engine)
    sessions = session_factory(engine)
    api = FastAPI(title="Scientific Experiments API | Lab 08 | Variant 15", version="0.8.0",
                  description="CRUD, SQLite, SQLAlchemy, Pydantic and asynchronous HTTPX statistics")
    api.state.engine = engine
    api.state.database_path = chosen

    def get_session() -> Iterator[Session]:
        with sessions() as session:
            yield session

    @api.get("/health", tags=["System"])
    def health() -> dict[str, str]:
        return {"status": "ok", "lab": "08", "variant": "15"}

    @api.get("/researchers", response_model=list[ResearcherResponse], tags=["Researchers"])
    def researchers(session: Session = Depends(get_session)) -> list[Researcher]:
        return ResearcherRepository(session).list_all()

    @api.post("/researchers", response_model=ResearcherResponse, status_code=201, tags=["Researchers"])
    def create_researcher(body: ResearcherCreate, session: Session = Depends(get_session)) -> Researcher:
        try:
            return ResearcherRepository(session).add(body.name)
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(409, "Researcher already exists") from exc

    @api.get("/researchers/{researcher_id}", response_model=ResearcherResponse, tags=["Researchers"])
    def get_researcher(researcher_id: int, session: Session = Depends(get_session)) -> Researcher:
        item = ResearcherRepository(session).get(researcher_id)
        if item is None:
            raise HTTPException(404, "Researcher not found")
        return item

    @api.get("/researchers/{researcher_id}/experiments", response_model=list[ExperimentResponse], tags=["Researchers"])
    def researcher_experiments(researcher_id: int, session: Session = Depends(get_session)) -> list[ExperimentResponse]:
        person = ResearcherRepository(session).get(researcher_id)
        if person is None:
            raise HTTPException(404, "Researcher not found")
        items = session.scalars(select(Experiment).where(Experiment.researcher_id == researcher_id)
                                .order_by(Experiment.date.asc(), Experiment.id.asc())).all()
        return [to_experiment_response(item) for item in items]

    @api.get("/researchers/{researcher_id}/statistics", response_model=ResearcherStatistics, tags=["Researchers"])
    def researcher_statistics(researcher_id: int, session: Session = Depends(get_session)) -> ResearcherStatistics:
        person = ResearcherRepository(session).get(researcher_id)
        if person is None:
            raise HTTPException(404, "Researcher not found")
        stats = ExperimentService(ExperimentRepository(session)).statistics(person.name)
        return ResearcherStatistics(researcher_id=person.id, researcher=person.name,
                                   count=stats.count, average=stats.average,
                                   minimum=stats.minimum, maximum=stats.maximum)

    # Fixed path MUST come before /experiments/{experiment_id}.
    @api.get("/experiments/statistics", response_model=StatisticsResponse, tags=["Experiments"])
    def experiment_statistics(
        researcher: str | None = None,
        session: Session = Depends(get_session),
    ) -> StatisticsResponse:
        stats = ExperimentService(ExperimentRepository(session)).statistics(researcher)
        return StatisticsResponse(count=stats.count, average=stats.average,
                                  minimum=stats.minimum, maximum=stats.maximum)

    @api.get("/experiments", response_model=list[ExperimentResponse], tags=["Experiments"])
    def list_experiments(
        researcher_id: int | None = Query(default=None, gt=0),
        researcher: str | None = None,
        min_result: float | None = None,
        max_result: float | None = None,
        date_order: Literal["asc", "desc"] = "asc",
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=100, ge=1, le=500),
        session: Session = Depends(get_session),
    ) -> list[ExperimentResponse]:
        if min_result is not None and max_result is not None and min_result > max_result:
            raise HTTPException(400, "min_result cannot exceed max_result")
        query = select(Experiment)
        if researcher_id is not None:
            query = query.where(Experiment.researcher_id == researcher_id)
        if researcher is not None:
            query = query.join(Researcher).where(Researcher.name == researcher)
        if min_result is not None:
            query = query.where(Experiment.result >= min_result)
        if max_result is not None:
            query = query.where(Experiment.result <= max_result)
        sort = Experiment.date.desc() if date_order == "desc" else Experiment.date.asc()
        query = query.order_by(sort, Experiment.id.asc()).offset(offset).limit(limit)
        return [to_experiment_response(item) for item in session.scalars(query)]

    @api.post("/experiments/batch-statistics", response_model=list[ResearcherStatistics], tags=["Async"])
    async def batch_statistics(body: ResearcherBatchRequest, request: Request) -> list[ResearcherStatistics]:
        # Real HTTP client call into in-process ASGI transport. No Internet or running server needed.
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=request.app), base_url="http://local",
                timeout=httpx.Timeout(body.timeout_seconds),
            ) as client:
                results = await fetch_many_statistics(
                    body.researcher_ids, client,
                    concurrency=body.concurrency, timeout_seconds=body.timeout_seconds,
                    attempts=body.attempts,
                )
        except asyncio.TimeoutError as exc:
            raise HTTPException(504, "Statistics request timed out") from exc
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                raise HTTPException(404, "Researcher not found in batch") from exc
            raise HTTPException(502, "Downstream HTTP error") from exc
        except httpx.RequestError as exc:
            raise HTTPException(502, "Downstream connection error") from exc
        return [ResearcherStatistics.model_validate(row) for row in results]

    @api.get("/experiments/{experiment_id}", response_model=ExperimentResponse, tags=["Experiments"])
    def get_experiment(experiment_id: int, session: Session = Depends(get_session)) -> ExperimentResponse:
        item = ExperimentRepository(session).get(experiment_id)
        if item is None:
            raise HTTPException(404, "Experiment not found")
        return to_experiment_response(item)

    @api.post("/experiments", response_model=ExperimentResponse, status_code=201, tags=["Experiments"])
    def create_experiment(body: ExperimentCreate, session: Session = Depends(get_session)) -> ExperimentResponse:
        person = ResearcherRepository(session).get(body.researcher_id)
        if person is None:
            raise HTTPException(404, "Researcher not found")
        record = ExperimentInput(name=body.name, researcher=person.name,
                                 parameter=body.parameter, result=body.result,
                                 date=body.date, notes=body.notes)
        try:
            item = ExperimentService(ExperimentRepository(session)).register(record)
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(409, "Experiment conflict") from exc
        return to_experiment_response(item)

    @api.patch("/experiments/{experiment_id}", response_model=ExperimentResponse, tags=["Experiments"])
    def patch_experiment(experiment_id: int, body: ExperimentUpdate,
                         session: Session = Depends(get_session)) -> ExperimentResponse:
        item = ExperimentRepository(session).get(experiment_id)
        if item is None:
            raise HTTPException(404, "Experiment not found")
        updates = body.model_dump(exclude_unset=True)
        if any(v is None for k, v in updates.items() if k != "notes"):
            raise HTTPException(422, "Non-null field cannot be null")
        for field, value in updates.items():
            setattr(item, field, value)
        try:
            session.commit()
            session.refresh(item)
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(409, "Invalid experiment update") from exc
        return to_experiment_response(item)

    @api.delete("/experiments/{experiment_id}", status_code=204, tags=["Experiments"])
    def delete_experiment(experiment_id: int, session: Session = Depends(get_session)) -> Response:
        if not ExperimentRepository(session).delete(experiment_id):
            raise HTTPException(404, "Experiment not found")
        return Response(status_code=204)


    return api


app = create_app()
