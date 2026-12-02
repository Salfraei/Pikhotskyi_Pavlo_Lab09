"""YAML-конфігурація, строгі перевірки, override через environment variable."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os
import yaml
from .exceptions import ConfigurationError

@dataclass(frozen=True, slots=True)
class AppConfig:
    input_path: Path
    output_path: Path
    allowed_parameters: frozenset[str]
    allowed_units: frozenset[str]
    strict: bool

def _require_section(raw: object, key: str) -> dict:
    if not isinstance(raw, dict) or not isinstance(raw.get(key), dict):
        raise ConfigurationError(f"Бракує секції {key}")
    return raw[key]

def load_config(path: Path) -> AppConfig:
    try:
        with path.open("r", encoding="utf-8") as source:
            raw = yaml.safe_load(source)
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigurationError("Неможливо прочитати конфігурацію") from exc
    inp = _require_section(raw, "input")
    out = _require_section(raw, "output")
    rules = _require_section(raw, "processing")
    try:
        src, dst = inp["path"], out["path"]
        parameters, units = rules["allowed_parameters"], rules["allowed_units"]
        strict = rules["strict"]
    except KeyError as exc:
        raise ConfigurationError("Відсутній обов'язковий ключ") from exc
    if not isinstance(src, str) or not src.strip() or not isinstance(dst, str) or not dst.strip():
        raise ConfigurationError("Некоректний шлях до файла")
    if not isinstance(parameters, list) or not parameters or any(not isinstance(x,str) or not x.strip() for x in parameters):
        raise ConfigurationError("allowed_parameters має бути списком непорожніх рядків")
    if not isinstance(units, list) or not units or any(not isinstance(x,str) or not x.strip() for x in units):
        raise ConfigurationError("allowed_units має бути списком непорожніх рядків")
    if type(strict) is not bool:
        raise ConfigurationError("strict має бути bool")
    env_mode = os.getenv("LAB06_STRICT")
    if env_mode is not None:
        if env_mode.lower() not in {"true", "false", "1", "0"}:
            raise ConfigurationError("LAB06_STRICT очікує true/false або 1/0")
        strict = env_mode.lower() in {"true", "1"}
    base = path.resolve().parent
    source_path, output_path = Path(src), Path(dst)
    source_path = source_path if source_path.is_absolute() else base / source_path
    output_path = output_path if output_path.is_absolute() else base / output_path
    if not source_path.is_file():
        raise ConfigurationError("Вхідного CSV не існує")
    if output_path == source_path or output_path.suffix.lower() != ".json":
        raise ConfigurationError("Output повинен бути окремим JSON-файлом")
    return AppConfig(source_path, output_path, frozenset(parameters), frozenset(units), strict)
