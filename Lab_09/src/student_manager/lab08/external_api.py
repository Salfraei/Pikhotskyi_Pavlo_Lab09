"""Concurrent HTTPX requests with retry, timeout, Task/gather and Semaphore."""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any
import httpx


async def fetch_json_with_retry(
    client: httpx.AsyncClient,
    url: str,
    *,
    attempts: int = 3,
    backoff: float = 0.05,
) -> dict[str, Any]:
    """Retry connection errors and 5xx responses; never retry 4xx."""
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    for attempt in range(attempts):
        try:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError("Expected JSON object")
            return data
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code < 500 or attempt == attempts - 1:
                raise
        except httpx.RequestError:
            if attempt == attempts - 1:
                raise
        await asyncio.sleep(backoff * (2 ** attempt))
    raise RuntimeError("Unexpected retry state")


async def fetch_researcher_statistics(
    client: httpx.AsyncClient,
    researcher_id: int,
    semaphore: asyncio.Semaphore,
    *,
    attempts: int = 3,
    backoff: float = 0.05,
) -> dict[str, Any]:
    async with semaphore:
        return await fetch_json_with_retry(
            client, f"/researchers/{researcher_id}/statistics",
            attempts=attempts, backoff=backoff,
        )


async def fetch_many_statistics(
    researcher_ids: list[int],
    client: httpx.AsyncClient,
    *,
    concurrency: int = 3,
    timeout_seconds: float = 5.0,
    attempts: int = 3,
    backoff: float = 0.05,
) -> list[dict[str, Any]]:
    if concurrency <= 0 or timeout_seconds <= 0:
        raise ValueError("concurrency and timeout must be positive")
    semaphore = asyncio.Semaphore(concurrency)
    tasks = [
        asyncio.create_task(fetch_researcher_statistics(
            client, researcher_id, semaphore, attempts=attempts, backoff=backoff,
        ))
        for researcher_id in researcher_ids
    ]
    try:
        results = await asyncio.wait_for(asyncio.gather(*tasks), timeout=timeout_seconds)
    except BaseException:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
    return list(results)
