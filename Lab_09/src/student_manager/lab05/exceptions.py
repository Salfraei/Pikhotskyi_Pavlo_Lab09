"""Власна ієрархія виключень предметної області."""

class ApplicationError(Exception):
    """Базова помилка застосунку."""

class ConfigurationError(ApplicationError):
    """Помилка YAML-конфігурації."""

class DataError(ApplicationError):
    """Базова помилка роботи з даними."""

class DataImportError(DataError):
    """Помилка файлового імпорту."""

class DataExportError(DataError):
    """Помилка експорту."""

class RecordValidationError(DataError):
    """Некоректний рядок CSV зі вказівкою на поле та номер рядка."""

    def __init__(self, message: str, *, line_number: int, field: str) -> None:
        super().__init__(message)
        self.line_number = line_number
        self.field = field
