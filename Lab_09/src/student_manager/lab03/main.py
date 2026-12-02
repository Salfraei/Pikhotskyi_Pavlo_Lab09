"""CLI лабораторної №3, варіант 15. Запуск: python -m student_manager.lab03.main."""
import argparse
from itertools import count, islice
from pathlib import Path
from student_manager.lab03.analytics import pairwise_differences, result_expression, summarize
from student_manager.lab03.batches import batched
from student_manager.lab03.benchmark import run_benchmarks
from student_manager.lab03.export import export_csv
from student_manager.lab03.iterators import ExperimentIdRange
from student_manager.lab03.models import ValidationCounts
from student_manager.lab03.pipeline import build_pipeline


def run_demo(paths: list[Path], researcher: str | None, minimum: float, maximum: float, first: int, batch_size: int) -> None:
    opts = dict(researcher=researcher, minimum=minimum, maximum=maximum)
    print('LAB03 / Scientific experiments / Variant 15')
    print('Input:', ', '.join(str(p) for p in paths))
    print('Iterator example:', list(ExperimentIdRange(1, 5)))
    print('Infinite iterator restricted with islice:', list(islice(count(1), 5)))
    print(); print('First matching records:')
    first_records = list(islice(build_pipeline(paths, **opts), first))
    for r in first_records:
        print(f'  ID={r.experiment_id:>5} researcher={r.researcher:<20} parameter={r.parameter:<12} result={r.result:8.2f}')

    counters = ValidationCounts()
    stats = summarize(build_pipeline(paths, counts=counters, **opts))
    print(); print(f'Validation: all={counters.total}, valid={counters.valid}, invalid={counters.invalid}')
    print(f'Selected={stats.count} | mean={stats.average:.3f} | min={stats.minimum} (ID={stats.min_id}) | max={stats.maximum} (ID={stats.max_id})')
    print('Researcher counts:', dict(stats.by_researcher))

    print(); print('First 5 pairwise differences:')
    for left_id, right_id, delta in islice(pairwise_differences(build_pipeline(paths, **opts)), 5):
        print(f'  {left_id} -> {right_id}: {delta:+.2f}')
    print(); print(f'First 2 batches of {batch_size}:')
    for batch in islice(batched(build_pipeline(paths, **opts), batch_size), 2):
        print(' ', [x.experiment_id for x in batch])
    first_ten_sum = sum(islice(result_expression(build_pipeline(paths, **opts)), 10))
    print(f'Sum of first 10 matching results (generator expression): {first_ten_sum:.2f}')
    result = Path('results/lab03_filtered.csv')
    count_exported = export_csv(build_pipeline(paths, **opts), result)
    print(f'Exported: {count_exported} records -> {result}')


def main() -> None:
    parser = argparse.ArgumentParser(description='Professional Python Lab 03, variant 15')
    parser.add_argument('--mode', choices=['demo','benchmark','all'], default='demo')
    parser.add_argument('--input', type=Path, nargs='+', default=[Path('data/experiments_sample.csv')])
    parser.add_argument('--researcher', default=None)
    parser.add_argument('--min-result', type=float, default=40.0)
    parser.add_argument('--max-result', type=float, default=100.0)
    parser.add_argument('--first', type=int, default=5)
    parser.add_argument('--batch-size', type=int, default=4)
    parser.add_argument('--sizes', nargs='+', type=int, default=[10_000,100_000,500_000])
    parser.add_argument('--early-count', type=int, default=1_000_000)
    args=parser.parse_args()
    if args.first < 0 or args.batch_size < 1 or args.min_result > args.max_result:
        parser.error('invalid first/batch-size/range')
    if args.mode in ('demo','all'):
        run_demo(args.input, args.researcher, args.min_result, args.max_result, args.first, args.batch_size)
    if args.mode in ('benchmark','all'):
        run_benchmarks(args.sizes, early_count=args.early_count)


if __name__ == '__main__':
    main()
