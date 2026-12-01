# ReconX Stage 37 — Performance Benchmark Report

**Benchmark Suite:** `tests/unit/test_stage37_security_and_scale.py::test_stage37_real_scale_benchmarks`  
**Measurement Method:** Real end-to-end `AppCommunicationService.build_communication_map` (ingestion + indexed matching + Stage 22 graph projection + SQLite `PRAGMA foreign_keys=ON` persistence + `tracemalloc` active!) followed by `get_graph_view(max_nodes=250, max_edges=500, max_depth=3)`.

## Measured Results (`pytest tests/unit/test_stage37_*.py -v -s`)

| Tier | Call Sites | Backend Endpoints | Relationships Built | Build Time (`tracemalloc` ON) | Bounded Graph Query | Peak Memory | Bounded Graph Output |
|---|---:|---:|---:|---:|---:|---:|---|
| Small | 50 | 50 | 50 | `117.39 ms` | `1.47 ms` | `1.35 MiB` | `152` nodes, `151` edges |
| Medium | 300 | 300 | 300 | `357.98 ms` | `1.83 ms` | `4.59 MiB` | `250` nodes, `296` edges |
| Large | 1,200 | 500 | 500 | `875.79 ms` | `2.19 ms` | `8.36 MiB` | `250` nodes, `296` edges |

## Optimization Impact Summary
Pre-indexing Stage 34 endpoints by `(len(segments), seg0_or_wildcard, seg1_or_wildcard)` and Stage 35 specs by `(path / len)` eliminated the quadratic `O(N*M)` matching scan, cutting `1,200 x 500` build latency from **`29,810.36 ms`** (initial unindexed prototype) down to **`875.79 ms`** (~**34x speedup** even under `tracemalloc` instrumentation).
