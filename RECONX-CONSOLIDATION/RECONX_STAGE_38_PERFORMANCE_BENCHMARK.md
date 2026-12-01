# ReconX Stage 38 — Performance Benchmark Report

## 1. Measured Benchmarks (`tests/unit/test_stage38_security_and_scale.py`, Latest Run `task-3018`)

Measured after final test edits using Python `time.perf_counter()` and `tracemalloc` across HTML, JS, HTTP, Stage 22 graph projection, and custom ReDoS-validated rule compilation:

| Scale Tier | Pages | Assets | Total Rules | Rule Compile (ms) | Correlation Pipeline (ms) | Graph Query (ms) | Peak Memory (MiB) | Graph Nodes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Small | 20 | 20 | 117 | 0.00 | 159.74 | 0.74 | 1.74 | 75 |
| Medium | 100 | 100 | 317 | 12.82 | 286.60 | 1.42 | 4.39 | 104 |
| Large | 300 | 300 | 1,117 | 100.42 | 612.66 | 1.75 | 11.10 | 147 |

All scale runs completed well below assertion bounds (`elapsed_ms < 25,000 ms`, `peak_mib < 256.0 MiB`, `graph_nodes <= 250`, `graph_edges <= 500`).
