# STAGE 43 — Performance & Scalability Report

**Benchmarks Verified via `test_stage43_real_measured_benchmarks` (`task-4796`) & Live Copy Reconciliation (`task-4815`):**

| Benchmark Operation | Measured Latency (`ms`) | Traced Peak Memory (`KB`) | Budget / Result |
|---|---:|---:|---|
| `reconcile_250_mixed_records` (`batch_size=50`, 5 checkpoints, SQLite persistence) | **`8,359.74 ms`** | **`2,084.3 KB`** (~`2.0 MB`) | `< 15,000 ms` budget — **PASS** |
| `idempotent_repeat_250_records` (signature index skip) | **`36.23 ms`** | **`473.8 KB`** | `< 100 ms` — **PASS** |
| `search_100x_multiform` (canonical + raw + alias + source_record_id SQL) | **`823.58 ms`** (`8.2 ms` avg) | **`1,006.3 KB`** | `< 3,000 ms` budget — **PASS** |
| `export_json_csv_200_entities` (redacted JSON + CSV generation) | **`203.79 ms`** | **`9,917.6 KB`** | Sub-250 ms — **PASS** |
| **Real `reconx.db` Copy Reconciliation (`665` multi-stage records)** | Sync batch complete | Checkpointed (`0` errors) | Consolidated `665 -> 537` canonical (`126` duplicates linked) |

## Indexing & Space-Reduction Design

- **Indexed $O(1)$ Exact Lookup (`get_entity_by_key_or_alias`):** Hits `(workspace_id, canonical_key)` / active `alias_key` directly via SQL index before running structured/similarity scans.
- **Typed Scoped Buckets:** Restricts structured and similarity candidate search strictly to matching `entity_type` (or host-family types) plus 3-character prefix/suffix blocking instead of $O(N^2)$ scans.
