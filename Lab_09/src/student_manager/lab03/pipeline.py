"""Lazy pipeline: CSV -> parsing -> cleaning -> validation -> normalization -> filtering."""
from collections.abc import Iterator, Sequence
from pathlib import Path
from student_manager.lab03.filters import clean_rows, filter_records, validate_records
from student_manager.lab03.models import Experiment, ValidationCounts
from student_manager.lab03.readers import read_many
from student_manager.lab03.transformations import normalize_records


def build_pipeline(
    paths: Sequence[Path],
    *,
    researcher: str | None = None,
    minimum: float | None = None,
    maximum: float | None = None,
    counts: ValidationCounts | None = None,
) -> Iterator[Experiment]:
    if not paths:
        raise ValueError('At least one CSV path required')
    if minimum is not None and maximum is not None and minimum > maximum:
        raise ValueError('minimum cannot exceed maximum')
    raw = read_many(paths)
    cleaned = clean_rows(raw)
    validated = validate_records(cleaned, counts)
    normalized = normalize_records(validated)
    return filter_records(normalized, researcher, minimum, maximum)
