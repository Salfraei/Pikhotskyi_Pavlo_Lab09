"""Асинхронне джерело вимірювань: перевіряється AsyncMock."""
from __future__ import annotations
from typing import Protocol

class AsyncClient(Protocol):
    async def fetch(self, experiment_id: int) -> dict[str, object]: ...

class AsyncMeasurementService:
    def __init__(self, client: AsyncClient) -> None:
        self.client = client
    async def get_value(self, experiment_id: int) -> float:
        payload = await self.client.fetch(experiment_id)
        value = payload["value"]
        if not isinstance(value, (float, int)) or isinstance(value, bool):
            raise ValueError("Від джерела очікується числове значення")
        return float(value)
