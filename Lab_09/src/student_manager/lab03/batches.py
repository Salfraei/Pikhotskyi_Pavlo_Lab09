"""Batching через itertools.islice."""
from collections.abc import Iterable, Iterator
from itertools import islice
from typing import TypeVar

T = TypeVar('T')


def batched(records: Iterable[T], size: int) -> Iterator[list[T]]:
    if size <= 0:
        raise ValueError('size must be positive')
    iterator = iter(records)
    while batch := list(islice(iterator, size)):
        yield batch
