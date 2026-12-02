"""Run a complete in-process REST API demonstration without starting Uvicorn."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
import httpx

from .api import create_app


async def demo(path: Path, *, reset: bool = False) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    if reset:
        path.unlink(missing_ok=True)
    api = create_app(path)
    lines: list[str] = ["Лабораторна №8 / варіант №15", "Scientific Experiments REST API"]
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=api),
                                     base_url="http://testserver") as client:
            health = await client.get("/health")
            lines.append(f"GET /health -> {health.status_code} {health.json()}")
            for name in ["Олена Коваль", "Ігор Мельник"]:
                response = await client.post("/researchers", json={"name": name})
                lines.append(f"POST /researchers -> {response.status_code} {name}")
            for body in [
                {"name":"Температура зразка", "researcher_id":1,"parameter":"temperature", "result":24.8,"date":"2026-10-01"},
                {"name":"Калібрування", "researcher_id":1,"parameter":"temperature", "result":27.2,"date":"2026-10-03"},
                {"name":"Тиск камери", "researcher_id":2,"parameter":"pressure", "result":103.5,"date":"2026-10-02"},
            ]:
                response = await client.post("/experiments", json=body)
                lines.append(f"POST /experiments -> {response.status_code} id={response.json().get('id')}")
            exp = await client.get("/experiments?min_result=20&max_result=30&date_order=desc")
            lines.append(f"GET /experiments range 20..30 -> {exp.status_code}, count={len(exp.json())}")
            stats = await client.get("/experiments/statistics")
            lines.append(f"GET /experiments/statistics -> {stats.json()}")
            patch = await client.patch("/experiments/1", json={"result":25.1})
            lines.append(f"PATCH /experiments/1 -> {patch.status_code}, result={patch.json().get('result')}")
            batch = await client.post("/experiments/batch-statistics", json={"researcher_ids":[1,2],"concurrency":2})
            lines.append(f"POST /experiments/batch-statistics -> {batch.status_code}, count={len(batch.json())}")
            wrong = await client.post("/experiments", json={"name":"Помилка", "researcher_id":1,
                                       "parameter":"temperature", "result":1e15,"date":"2026-10-01"})
            lines.append(f"POST invalid experiment -> {wrong.status_code}")
            lines.append("Swagger UI: http://127.0.0.1:8000/docs (after uvicorn launch)")
    finally:
        api.state.engine.dispose()
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Lab08 scientific experiments REST API")
    parser.add_argument("--db", type=Path, default=Path("data/lab08_demo.sqlite3"))
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()
    print(asyncio.run(demo(args.db, reset=args.reset)))


if __name__ == "__main__":
    main()
