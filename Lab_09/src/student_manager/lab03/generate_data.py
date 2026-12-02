"""Відтворювані синтетичні CSV для навчального експерименту."""
import argparse
import csv
from pathlib import Path

RESEARCHERS = ('Іваненко Олена', 'Коваль Петро', 'Мельник Ірина', 'Бондар Андрій', 'Шевченко Марія')
PARAMETERS = ('temperature', 'pressure', 'voltage', 'humidity')


def generate_csv(path: Path, count: int, *, invalid: bool = True) -> None:
    if count < 1:
        raise ValueError('count must be positive')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(('experiment_id', 'name', 'researcher', 'parameter', 'result', 'date'))
        for i in range(1, count + 1):
            result: str | float = round(25.0 + ((i * 37) % 9000) / 100, 2)
            if invalid and i % 12_347 == 0:
                result = 'bad_value'
            date = f'2026-10-{(i % 28) + 1:02d}'
            if invalid and i % 17_239 == 0:
                date = '2026-19-01'
            writer.writerow((i, f'Experiment {i}', RESEARCHERS[(i - 1) % len(RESEARCHERS)],
                             PARAMETERS[(i - 1) % len(PARAMETERS)], result, date))


def main() -> None:
    p = argparse.ArgumentParser(description='Generate reproducible experiment data')
    p.add_argument('--count', type=int, default=100_000)
    p.add_argument('--output', type=Path, default=Path('data/generated_100000.csv'))
    args = p.parse_args()
    generate_csv(args.output, args.count)
    print(f'Generated {args.count:,} rows -> {args.output}')


if __name__ == '__main__':
    main()
