"""Pydantic v2 contracts for HTTP requests and responses."""
from __future__ import annotations

import datetime as dt
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class ResearcherCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("researcher name must be nonempty")
        return value

class ResearcherResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str

class ExperimentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    researcher_id: int = Field(gt=0)
    parameter: str = Field(min_length=1, max_length=80)
    result: float = Field(ge=-1e12, le=1e12, allow_inf_nan=False)
    date: dt.date
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("name", "parameter")
    @classmethod
    def strip_nonempty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must be nonempty")
        return value

class ExperimentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    result: float | None = Field(default=None, ge=-1e12, le=1e12, allow_inf_nan=False)
    date: dt.date | None = None
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("name must be nonempty")
        return value

class ExperimentResponse(BaseModel):
    id: int
    name: str
    researcher_id: int
    researcher: str
    parameter: str
    result: float
    date: dt.date
    notes: str | None

class StatisticsResponse(BaseModel):
    count: int
    average: float | None
    minimum: float | None
    maximum: float | None

class ResearcherStatistics(StatisticsResponse):
    researcher_id: int
    researcher: str

class ResearcherBatchRequest(BaseModel):
    researcher_ids: list[int] = Field(min_length=1, max_length=30)
    concurrency: int = Field(default=3, ge=1, le=10)
    timeout_seconds: float = Field(default=5.0, gt=0, le=30)
    attempts: int = Field(default=3, ge=1, le=5)

    @field_validator("researcher_ids")
    @classmethod
    def validate_ids(cls, values: list[int]) -> list[int]:
        if any(v <= 0 for v in values):
            raise ValueError("IDs must be positive")
        if len(set(values)) != len(values):
            raise ValueError("IDs must be unique")
        return values
