"""Власний context manager із логуванням тривалості та помилок."""
from __future__ import annotations
from contextlib import contextmanager
from collections.abc import Iterator
import logging
from time import perf_counter

@contextmanager
def logged_operation(name: str, logger: logging.Logger) -> Iterator[None]:
    start = perf_counter()
    logger.info("%s: початок", name)
    try:
        yield
    except Exception:
        logger.exception("%s: помилка", name)
        raise
    else:
        logger.info("%s: завершено за %.4f с", name, perf_counter() - start)
