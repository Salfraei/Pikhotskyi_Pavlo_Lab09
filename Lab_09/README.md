# Облік результатів наукових експериментів — лабораторна №9

## Description

**Дисципліна:** Професійний Python; індивідуальний variant: **15**.
Тема: **«Паралельність, багатопроцесність та оптимізація»**. Робота розвиває один наскрізний проєкт лабораторних №1–8 без зміни їхніх точок входу й API. Усі файли в каталозі **`Lab_09/`**, PDF — **`report/Pikhotskyi_Pavlo_Lab09_V15.pdf`**.

Для експериментів використано реальні предметні дані — `ExperimentResult(experiment_id, name, researcher, parameter, result, date)` і `ExperimentSeries`. Досліджуються середнє, мінімум, максимум, стандартне відхилення, фільтрація діапазону, статистика за дослідником, CPU-bound `expensive_score` та I/O-bound зчитування CSV.

**Порівнювані реалізації:** базові Python loops, NumPy vectorization, `ThreadPoolExecutor`, `ProcessPoolExecutor`; окремо `threading.Thread` з `Lock` та `multiprocessing.Process`. Застосовано `timeit`, `perf_counter`, `cProfile`, `tracemalloc`, повторні benchmark та кеш зі скиданням після змін. Звіти CSV/JSON і графіки у `results/` отримано під час запусків. Наявність процесів сама по собі не гарантує speedup.

## Requirements

Windows 10/11, Visual Studio Code, Python **3.12**, PowerShell, Git. Вимагається підтримка `multiprocessing` (для Windows виклики виконуються через модуль із `if __name__ == "__main__"`). Використовуються NumPy та залежності попередніх лабораторних FastAPI/SQLAlchemy.

## Installation

```powershell
cd "D:\Labs\prof PY\Pikhotskyi_Pavlo_Lab09\Lab_09"
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## Run

Основна точка входу: `python -m student_manager.lab09.main` (використовуй Python із `.venv`).

```powershell
.\.venv\Scripts\python.exe -m student_manager.lab09.main --mode demo
.\.venv\Scripts\python.exe -m student_manager.lab09.main --mode benchmark --sizes 10000 100000 500000 --repeats 2 --results results/recent_benchmark
.\.venv\Scripts\python.exe -m student_manager.lab09.main --mode profile
.\.venv\Scripts\python.exe -m student_manager.lab09.main --mode cache
.\.venv\Scripts\python.exe -m student_manager.lab09.main --mode io
.\.venv\Scripts\python.exe -m pytest -v
```

У режимі `benchmark` вимірюються щонайменше 3 обсяги dataset і конфігурації 1/2/4/8 workers; обчислюються фактичні `median_s` та відношення baseline/optimized. Детальні таблиці: `results/benchmark_results.csv`, `results/worker_scaling.csv`, `results/cpu_worker_scaling.csv`, `results/io_benchmark.csv`, `results/cache_benchmark.json`, `results/profiling_summary.json`. Для демонстрації на комп'ютері використовуй власний запуск: час і speedup залежать від CPU, ОС та конфігурації.

## Project structure

```text
Lab_09/
├── README.md, pyproject.toml, .gitignore, .gitattributes
├── data/                           # вихідні дані CSV
├── src/student_manager/
│   ├── main.py, models.py, services.py ...
│   ├── lab02/, lab03/, lab04/, lab05/, lab06/, lab07/, lab08/
│   └── lab09/
│       ├── analytics.py, models.py, parallel.py
│       ├── benchmark.py, profiling.py, io_data.py, main.py
├── tests/                          # функціональні й performance-correctness тести
├── benchmarks/                     # додаткові інструкції
├── results/                        # cProfile, tracemalloc, таблиці, графіки
├── docs/                           # схеми та пояснення
└── report/
    └── Pikhotskyi_Pavlo_Lab09_V15.pdf
```

## Author

**Піхоцький Павло**, група **ФеП-31**. Викладач: **Свелеба Сергій Андрійович**. Варіант **№15**.
