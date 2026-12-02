"""Бенчмарк із піковою пам'яттю (RSS) окремих процесів eager/lazy.

Окремий процес потрібен, щоб peak memory одного методу не впливав на другий.
На Linux використовує resource.ru_maxrss; на Windows — GetProcessMemoryInfo.
"""
import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path
from student_manager.lab03.analytics import Summary, summarize
from student_manager.lab03.filters import clean_rows, filter_records, validate_records
from student_manager.lab03.generate_data import generate_csv
from student_manager.lab03.pipeline import build_pipeline
from student_manager.lab03.readers import read_many
from student_manager.lab03.transformations import normalize_records


def eager_process(path: Path, minimum: float = 55.0, maximum: float = 95.0) -> Summary:
    """Повна eager-матеріалізація валідного набору та відфільтрованих записів."""
    all_records = list(validate_records(clean_rows(read_many([path]))))
    normalized = list(normalize_records(all_records))
    del all_records
    selected = list(filter_records(normalized, minimum=minimum, maximum=maximum))
    del normalized
    return summarize(selected)


def lazy_process(path: Path, minimum: float = 55.0, maximum: float = 95.0) -> Summary:
    return summarize(build_pipeline([path], minimum=minimum, maximum=maximum))


def first_lazy(path: Path) -> int | None:
    stream = build_pipeline([path], minimum=55.0, maximum=95.0)
    try:
        item = next(stream, None)
        return item.experiment_id if item else None
    finally:
        stream.close()


def first_eager(path: Path) -> int | None:
    items = list(build_pipeline([path], minimum=55.0, maximum=95.0))
    return items[0].experiment_id if items else None


def peak_rss_mb() -> float:
    if sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes
        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        psapi = ctypes.WinDLL('psapi', use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS), wintypes.DWORD]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        info = PROCESS_MEMORY_COUNTERS()
        info.cb = ctypes.sizeof(info)
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(info),info.cb):
            raise OSError('Cannot determine peak memory with GetProcessMemoryInfo')
        return info.PeakWorkingSetSize / (1024 * 1024)
    import resource
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS uses bytes; Linux uses KiB
    return value / (1024 * 1024 if sys.platform == 'darwin' else 1024)


def run_worker(method: str, path: Path) -> None:
    started = time.perf_counter()
    if method == 'eager':
        result = eager_process(path)
        output = {'selected':result.count,'average':result.average,'minimum':result.minimum,'maximum':result.maximum}
    elif method == 'lazy':
        result = lazy_process(path)
        output = {'selected':result.count,'average':result.average,'minimum':result.minimum,'maximum':result.maximum}
    elif method == 'first_eager':
        output = {'first_id':first_eager(path)}
    elif method == 'first_lazy':
        output = {'first_id':first_lazy(path)}
    else:
        raise ValueError('Unknown method')
    output['seconds'] = round(time.perf_counter()-started,6)
    output['peak_rss_mb'] = round(peak_rss_mb(),4)
    print(json.dumps(output,ensure_ascii=False))


def measure(method: str, path: Path) -> dict:
    proc = subprocess.run([sys.executable,'-m','student_manager.lab03.benchmark','--worker',method,'--file',str(path)],
        capture_output=True,text=True,encoding='utf-8',check=True)
    return json.loads(proc.stdout)


def run_benchmarks(
    sizes: list[int], *,
    output_dir: Path = Path('results'),
    data_dir: Path = Path('data'),
    early_count: int = 1_000_000,
) -> list[dict[str, float | int]]:
    if not sizes or any(n<=0 for n in sizes) or early_count<=0:
        raise ValueError('Sizes must be positive')
    output_dir.mkdir(parents=True,exist_ok=True)
    data_dir.mkdir(parents=True,exist_ok=True)
    rows=[]
    for n in sizes:
        path=data_dir/f'experiments_{n}.csv'
        if not path.exists(): generate_csv(path,n)
        eager=measure('eager',path)
        lazy=measure('lazy',path)
        for field in ('selected','minimum','maximum'):
            if eager[field]!=lazy[field]:raise AssertionError(f'Different results: {field}')
        if abs(eager['average']-lazy['average'])>1e-7:
            raise AssertionError('Eager and lazy means differ')
        row={'records':n,'selected':eager['selected'],
             'eager_s':eager['seconds'],'lazy_s':lazy['seconds'],
             'eager_peak_mb':eager['peak_rss_mb'],'lazy_peak_mb':lazy['peak_rss_mb']}
        rows.append(row)
        print(f"{n:>9,} | eager={row['eager_s']:7.3f}s {row['eager_peak_mb']:7.2f}MB | lazy={row['lazy_s']:7.3f}s {row['lazy_peak_mb']:7.2f}MB",flush=True)
    with (output_dir/'lab03_benchmark.csv').open('w',encoding='utf-8-sig',newline='') as h:
        writer=csv.DictWriter(h,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

    path=data_dir/f'experiments_{early_count}.csv'
    if not path.exists():generate_csv(path,early_count)
    eager=measure('first_eager',path)
    lazy=measure('first_lazy',path)
    if eager['first_id']!=lazy['first_id']:
        raise AssertionError('Different first matching record')
    early={'records':early_count,'first_id':eager['first_id'],
           'eager_first_s':eager['seconds'],'lazy_first_s':lazy['seconds'],
           'eager_peak_mb':eager['peak_rss_mb'],'lazy_peak_mb':lazy['peak_rss_mb']}
    (output_dir/'lab03_early_termination.json').write_text(json.dumps(early,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Early termination:',early,flush=True)
    return rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--worker',choices=['eager','lazy','first_eager','first_lazy'],required=True)
    parser.add_argument('--file',type=Path,required=True)
    args=parser.parse_args()
    run_worker(args.worker,args.file)


if __name__=='__main__': main()
