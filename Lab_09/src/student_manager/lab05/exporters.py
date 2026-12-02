"""Потоковий атомарний JSON/JSONL-експорт із гарантованим очищенням tmp."""
from __future__ import annotations
from collections.abc import Iterable
import json
import os
from pathlib import Path
import tempfile
from student_manager.lab05.exceptions import DataExportError
from student_manager.lab05.models import ExperimentRecord

def export_records(records: Iterable[ExperimentRecord], path: Path) -> int:
    """Не змінює попередній output, якщо ітератор або файловий запис завершився помилкою."""
    temp_path: Path | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=path.parent, prefix="." + path.name + ".",
                                         suffix=".tmp", delete=False) as out:
            temp_path = Path(out.name)
            is_jsonl = path.suffix.lower() == ".jsonl"
            if not is_jsonl:
                out.write("[\n")
            count = 0
            for record in records:
                if not is_jsonl and count:
                    out.write(",\n")
                json.dump(record.to_dict(), out, ensure_ascii=False, allow_nan=False)
                if is_jsonl:
                    out.write("\n")
                count += 1
            if not is_jsonl:
                out.write("\n]\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp_path, path)  # той самий каталог / файловий розділ
        return count
    except (OSError, TypeError, ValueError) as error:
        raise DataExportError(f"Не вдалося експортувати дані до {path}") from error
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
