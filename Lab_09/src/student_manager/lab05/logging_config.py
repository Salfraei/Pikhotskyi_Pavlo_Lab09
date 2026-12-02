"""Налаштування logging із ротацією та записом UTF-8."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

def configure_logging(level: str, path: Path) -> logging.Logger:
    path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("student_manager.lab05")
    logger.setLevel(getattr(logging, level))
    logger.propagate = False
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    for handler in (
        RotatingFileHandler(path, maxBytes=1_000_000, backupCount=2, encoding="utf-8"),
        logging.StreamHandler(),
    ):
        handler.setFormatter(formatter)
        handler.setLevel(getattr(logging, level))
        logger.addHandler(handler)
    return logger
