# Benchmark scripts

Launch from the project root:

```powershell
.\.venv\Scripts\python.exe -m student_manager.lab09.main --mode benchmark
```

Outputs: `results/benchmark_results.csv`, `worker_scaling.csv`, `cpu_worker_scaling.csv`, `io_benchmark.csv`, `performance_summary.json`, `cprofile_top20.txt`, `profiling_summary.json`, `cache_benchmark.json`.

CPU-intensive loops are included to expose the GIL effect. No fake waits are used in file I/O benchmarks. Each method is checked against the baseline before its measured row is saved.
