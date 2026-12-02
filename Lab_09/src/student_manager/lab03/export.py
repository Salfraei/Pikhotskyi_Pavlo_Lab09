"""Стримінговий експорт результатів без накопичення колекції у RAM."""
import csv
from collections.abc import Iterable
from pathlib import Path
from student_manager.lab03.models import Experiment


def export_csv(records: Iterable[Experiment], path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(('experiment_id', 'name', 'researcher', 'parameter', 'result', 'date'))
        for item in records:
            writer.writerow((item.experiment_id, item.name, item.researcher, item.parameter,
                             f'{item.result:.2f}', item.date.isoformat()))
            count += 1
    return count
