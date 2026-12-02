"""Помилки предметної області з контрольованою діагностикою."""
class LabError(Exception):
    """Базовий клас помилок."""
class ValidationError(LabError):
    def __init__(self, message: str, *, field: str = "", line: int | None = None) -> None:
        super().__init__(message)
        self.field = field
        self.line = line
class ConfigurationError(LabError):
    """Некоректний YAML."""
class DataImportError(LabError):
    """Некоректний вхідний файл."""
class DataExportError(LabError):
    """Помилка експорту."""
class RepositoryError(LabError):
    """Неможлива операція з репозиторієм."""
