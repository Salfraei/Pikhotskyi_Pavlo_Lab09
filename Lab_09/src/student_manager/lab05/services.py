"""Streaming pipeline, strict/tolerant policies and atomic error report."""
from __future__ import annotations

import csv
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
import logging
import os
from pathlib import Path
import tempfile

from student_manager.lab05.config import AppConfig
from student_manager.lab05.exceptions import RecordValidationError
from student_manager.lab05.exporters import export_records
from student_manager.lab05.models import ExperimentRecord
from student_manager.lab05.readers import read_csv_rows
from student_manager.lab05.utils import logged_operation
from student_manager.lab05.validators import parse_record


@dataclass(slots=True)
class ImportStatistics:
    total: int = 0
    valid: int = 0
    invalid: int = 0
    exported: int = 0


def iter_valid_records(
    path: Path,
    *,
    allowed_parameters: frozenset[str],
    skip_invalid: bool,
    statistics: ImportStatistics,
    logger: logging.Logger,
    on_invalid: Callable[[RecordValidationError], None] | None = None,
) -> Iterator[ExperimentRecord]:
    """Yield valid records one by one; never collect invalid rows in RAM."""
    for line_number, row in read_csv_rows(path):
        statistics.total += 1
        try:
            record = parse_record(
                row,
                line_number=line_number,
                allowed_parameters=allowed_parameters,
            )
        except RecordValidationError as error:
            statistics.invalid += 1
            logger.warning(
                "Некоректний запис, рядок %d, поле %s: %s",
                error.line_number,
                error.field,
                error,
            )
            if on_invalid is not None:
                on_invalid(error)
            if skip_invalid:
                continue
            raise
        else:
            statistics.valid += 1
            yield record


@contextmanager
def error_report_writer(
    path: Path | None,
) -> Iterator[Callable[[RecordValidationError], None] | None]:
    """Stream rejected-row diagnostics to a temporary CSV, then replace atomically."""
    if path is None:
        yield None
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=path.parent,
            prefix="." + path.name + ".",
            suffix=".tmp",
            delete=False,
        ) as file:
            temporary = Path(file.name)
            writer = csv.writer(file)
            writer.writerow(("line_number", "field", "reason"))

            def log_rejected(error: RecordValidationError) -> None:
                writer.writerow((error.line_number, error.field, str(error)))

            yield log_rejected
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def run_pipeline(config: AppConfig, logger: logging.Logger) -> ImportStatistics:
    """Validate CSV and atomically publish JSON plus optional diagnostics CSV."""
    stats = ImportStatistics()
    with logged_operation("CSV -> JSON", logger):
        with error_report_writer(config.error_report_path) as rejected:
            source = iter_valid_records(
                config.input_path,
                allowed_parameters=config.allowed_parameters,
                skip_invalid=config.skip_invalid,
                statistics=stats,
                logger=logger,
                on_invalid=rejected,
            )
            stats.exported = export_records(source, config.output_path)
    logger.info(
        "Підсумок: total=%d, valid=%d, invalid=%d, exported=%d",
        stats.total,
        stats.valid,
        stats.invalid,
        stats.exported,
    )
    return stats
