"""Практичний дослід inheritance vs composition для обробки записів."""

from typing import Protocol


class BaseProcessor:
    def process(self, record: str) -> str:
        return record.strip()


class LowercaseProcessor(BaseProcessor):
    def process(self, record: str) -> str:
        return super().process(record).lower()


class RecordParser(Protocol):
    def parse(self, record: str) -> str: ...


class TrimParser:
    def parse(self, record: str) -> str:
        return record.strip()


class RecordFormatter(Protocol):
    def format(self, text: str) -> str: ...


class LowercaseFormatter:
    def format(self, text: str) -> str:
        return text.lower()


class ComposedProcessor:
    def __init__(
        self, parser: RecordParser, formatter: RecordFormatter
    ) -> None:
        self._parser = parser
        self._formatter = formatter

    def process(self, record: str) -> str:
        return self._formatter.format(self._parser.parse(record))
