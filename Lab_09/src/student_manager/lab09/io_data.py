"""Reproducible CSV input for realistic I/O-bound benchmarks."""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from random import Random


def generate_csv_files(directory: Path, file_count: int = 8, rows_per_file: int = 3000, seed: int = 15) -> list[Path]:
    if file_count <= 0 or rows_per_file < 0:
        raise ValueError("Invalid files/rows count")
    directory.mkdir(parents=True, exist_ok=True)
    random = Random(seed)
    files: list[Path] = []
    for file_index in range(file_count):
        path = directory / f"experiments_part_{file_index + 1:02}.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["experiment_id", "name", "researcher", "parameter", "result", "date"])
            for i in range(rows_per_file):
                value = round(random.uniform(5.0, 100.0), 5)
                writer.writerow([file_index * rows_per_file + i + 1, f"Experiment {i+1}",
                                 f"Researcher {file_index % 4 + 1}", "temperature", value, date(2026, 11, 20).isoformat()])
        files.append(path)
    return files
