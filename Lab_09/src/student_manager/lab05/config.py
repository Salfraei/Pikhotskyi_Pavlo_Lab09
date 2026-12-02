"""Fail-fast завантаження та валідація YAML-конфігурації."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import logging
import yaml
from student_manager.lab05.exceptions import ConfigurationError

@dataclass(frozen=True, slots=True)
class AppConfig:
    input_path: Path
    output_path: Path
    allowed_parameters: frozenset[str]
    skip_invalid: bool
    log_level: str
    log_path: Path
    error_report_path: Path | None = None


def _mapping(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ConfigurationError(f"Неправильний розділ YAML: {field}")
    return value


def _path(base: Path, raw: Any, key: str) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise ConfigurationError(f"Невірний шлях у конфігурації: {key}")
    path = Path(raw)
    return path if path.is_absolute() else base / path


def load_config(path: Path) -> AppConfig:
    """Читає YAML через safe_load та відхиляє неправильні налаштування до старту."""
    try:
        with path.open("r", encoding="utf-8") as file:
            document = yaml.safe_load(file)
    except (OSError, yaml.YAMLError) as error:
        raise ConfigurationError(f"Не вдалося прочитати YAML: {path}") from error
    raw = _mapping(document, "root")
    try:
        input_ = _mapping(raw["input"], "input")
        output = _mapping(raw["output"], "output")
        processing = _mapping(raw["processing"], "processing")
        logging_cfg = _mapping(raw["logging"], "logging")
        allowed = processing["allowed_parameters"]
        skip_invalid = processing["skip_invalid"]
        level = logging_cfg["level"]
    except KeyError as error:
        raise ConfigurationError(f"У YAML бракує ключа: {error.args[0]}") from error
    if (not isinstance(allowed, list) or not allowed or
            any(not isinstance(p, str) or not p.strip() for p in allowed)):
        raise ConfigurationError("allowed_parameters має бути непорожнім списком рядків")
    if type(skip_invalid) is not bool:
        raise ConfigurationError("skip_invalid має бути true або false")
    if not isinstance(level, str) or level.upper() not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise ConfigurationError("Некоректний logging.level")
    base = path.resolve().parent
    input_path = _path(base, input_.get("path"), "input.path")
    output_path = _path(base, output.get("path"), "output.path")
    log_path = _path(base, logging_cfg.get("path"), "logging.path")
    optional_errors = output.get("errors_csv")
    errors_path = _path(base, optional_errors, "output.errors_csv") if optional_errors is not None else None
    if output_path.suffix.lower() not in {".json", ".jsonl"}:
        raise ConfigurationError("Результат повинен мати формат .json або .jsonl")
    if not input_path.is_file():
        raise ConfigurationError(f"Вхідний CSV не знайдено: {input_path}")
    if (errors_path == input_path or errors_path == output_path or errors_path == log_path
            or input_path == output_path or log_path == input_path
            or log_path == output_path):
        raise ConfigurationError("Вихідні шляхи не можуть збігатися з вхідним файлом")
    return AppConfig(input_path, output_path, frozenset(p.strip() for p in allowed),
                     skip_invalid, level.upper(), log_path, errors_path)
