"""Власні iterator / iterable для демонстрації Python iterator protocol."""
from collections.abc import Iterator


class ExperimentIdIterator(Iterator[int]):
    def __init__(self, start: int, stop: int) -> None:
        self.current = start
        self.stop = stop

    def __iter__(self) -> "ExperimentIdIterator":
        return self

    def __next__(self) -> int:
        if self.current >= self.stop:
            raise StopIteration
        value = self.current
        self.current += 1
        return value


class ExperimentIdRange:
    """На відміну від iterator можна обійти багато разів."""

    def __init__(self, start: int, stop: int) -> None:
        self.start = start
        self.stop = stop

    def __iter__(self) -> ExperimentIdIterator:
        return ExperimentIdIterator(self.start, self.stop)
