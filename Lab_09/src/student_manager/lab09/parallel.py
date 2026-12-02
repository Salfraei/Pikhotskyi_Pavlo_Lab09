"""Thread / process executors, raw processes, synchronization and I/O."""
from __future__ import annotations

import csv
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing import Process, Queue
from pathlib import Path
from threading import Lock, Thread
from typing import Sequence

from .analytics import expensive_score
from .analytics import statistics_python


def _chunks(values: Sequence[float], workers: int) -> list[list[float]]:
    if workers <= 0:
        raise ValueError("workers must be positive")
    if not values:
        return []
    n = max(1, (len(values) + workers - 1) // workers)
    return [list(values[i:i + n]) for i in range(0, len(values), n)]


def _partial(values: list[float]) -> tuple[int, float, float, float, float]:
    return (len(values), sum(values), sum(x * x for x in values), min(values), max(values))


def _combine(parts: list[tuple[int, float, float, float, float]]) -> dict[str, float]:
    if not parts:
        return statistics_python([])
    n = sum(part[0] for part in parts)
    total = sum(part[1] for part in parts)
    mean = total / n
    variance = max(0.0, sum(part[2] for part in parts) / n - mean * mean)
    return {"count": n, "average": mean, "minimum": min(p[3] for p in parts),
            "maximum": max(p[4] for p in parts), "std": variance ** 0.5}


def statistics_threads(values: Sequence[float], workers: int = 4) -> dict[str, float]:
    chunks = _chunks(values, workers)
    if not chunks:
        return statistics_python([])
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return _combine(list(executor.map(_partial, chunks)))


def statistics_processes(values: Sequence[float], workers: int = 4) -> dict[str, float]:
    chunks = _chunks(values, workers)
    if not chunks:
        return statistics_python([])
    with ProcessPoolExecutor(max_workers=workers) as executor:
        return _combine(list(executor.map(_partial, chunks)))


def _score_chunk(task: tuple[list[float], int]) -> list[float]:
    chunk, iterations = task
    return [expensive_score(x, iterations) for x in chunk]


def score_threads(values: Sequence[float], workers: int = 4, iterations: int = 60) -> list[float]:
    tasks = [(ch, iterations) for ch in _chunks(values, workers)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return [value for group in pool.map(_score_chunk, tasks) for value in group]


def score_processes(values: Sequence[float], workers: int = 4, iterations: int = 60) -> list[float]:
    tasks = [(ch, iterations) for ch in _chunks(values, workers)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return [value for group in pool.map(_score_chunk, tasks) for value in group]


def safe_increment_example(workers: int = 4, per_worker: int = 1000) -> int:
    """Use raw threading.Thread plus Lock for a shared counter."""
    counter = [0]
    lock = Lock()

    def increment() -> None:
        for _ in range(per_worker):
            with lock:
                counter[0] += 1

    threads = [Thread(target=increment) for _ in range(workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return counter[0]


def _process_worker(queue: Queue, value: int) -> None:
    queue.put(value * value)


def raw_process_example(value: int = 7) -> int:
    """Explicit multiprocessing.Process and Queue, safe if called under __main__."""
    queue: Queue = Queue()
    child = Process(target=_process_worker, args=(queue, value))
    child.start()
    output = queue.get(timeout=10.0)
    child.join(timeout=10.0)
    if child.exitcode != 0:
        raise RuntimeError("Child process failed")
    queue.close()
    queue.join_thread()
    return output


def read_experiment_file(path: Path) -> tuple[int, float]:
    """Actual streaming file I/O, no artificial sleeps."""
    total = 0.0
    count = 0
    with path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            total += float(row["result"])
            count += 1
    return count, total


def load_files_sequential(paths: Sequence[Path]) -> list[tuple[int, float]]:
    return [read_experiment_file(path) for path in paths]


def load_files_threads(paths: Sequence[Path], workers: int = 4) -> list[tuple[int, float]]:
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(read_experiment_file, paths))
