# ReconX Stage 36 — Performance & Memory Benchmark Report

## 1. Empirical Scale Measurements

Measured in `tests/unit/test_stage36_security_and_scale.py::test_stage36_performance_and_memory_benchmarks` using Python `time.perf_counter()` and `tracemalloc.get_traced_memory()` against full `ApiParameterService.build_inventory(...)` including query-string parsing, static JS extraction, correlation, shared catalogue assembly, SHA-256 snapshot creation, Stage 22 topology projection, and SQLite FK persistence:

| Workload Tier | Input Volume | Measured Elapsed Time | Peak Python Allocation (`tracemalloc`) | Budget Threshold |
|---|---|---:|---:|---:|
| Small | `5` endpoints × `5` query params (`25` occurrences) + `5` JS sources | **`0.0866 s`** | **`1.09 MiB`** | `< 2.0 s` (PASS) |
| Medium | `50` endpoints × `10` query params (`500` occurrences) + `50` JS sources | **`0.5979 s`** | **`12.70 MiB`** | `< 5.0 s` (PASS) |
| Large | `200` endpoints × `15` query params (`3,000` occurrences) + `50` JS sources | **`3.3166 s`** | **`62.35 MiB`** | `< 15.0 s` (PASS) |

## 2. Optimization Analysis

Initial benchmarking against row-by-row SQLAlchemy `insert().values(...)` statements took `15.613 s` at the 3,000-occurrence scale. Refactoring `ApiParameterRepository.save_session` and `save_changes` (`src/reconx/core/api_parameters/persistence.py`) to batched SQLAlchemy bulk `insert()` lists reduced large-scale end-to-end execution + DB commit time by **4.7x** (down to `3.3166 s` under `tracemalloc` instrumentation).
