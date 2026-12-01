# STAGE 41 — Performance & Reliability Benchmarks

**Audit Date:** 2026-11-29  
**Measured By:** `test_stage41_real_measured_scale_and_memory_benchmarks` ([test_stage41_security_and_scale.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage41_security_and_scale.py#L101-L152)) using `time.perf_counter()` and `tracemalloc`

---

## 1. Real Measured Execution & Memory Benchmarks (`S41_BENCH_JSON`)

| Benchmark Workload | Measured Elapsed Time | Peak Traced Memory | Assertion Budget & Outcome |
|---|---:|---:|---|
| **`normalize_1000_versions`** (`1,000` mixed SemVer/partial/CalVer/OpenSSH/range/unknown parses) | **`81.7 ms`** | **`1,304.3 KiB`** | `< 2,000.0 ms` — **PASS** |
| **`evaluate_250_tech_inventory`** (full Stage 41 evaluation + SQLite persistence of `250` detections) | **`418.41 ms`** | **`2,981.6 KiB`** | `< 6,000.0 ms` — **PASS** |
| **`external_refresh_partial_fault`** (mocked multi-provider refresh with `npm_registry` HTTP `503` failure isolation) | **`58.71 ms`** | **`218.9 KiB`** | Partial fault isolated cleanly — **PASS** |
| **`cancel_session_roundtrip`** (session cancellation persistence on 250-eval session) | **`45.38 ms`** | **`607.4 KiB`** | Graceful cancellation persisted — **PASS** |

## 2. Reliability & Fault Isolation Properties

- Individual external provider failures (`HTTP 503` on `npm_registry` inside `bench_fetcher`) record `status = "failed"` on that adapter's `RefreshHistoryRecord` without halting healthy sibling feeds (`endoflife_date`, `github_releases`).
- Bounded execution ceilings (`max_technologies = 500`, `request_timeout_seconds = 10.0`, `max_concurrency = 4`) protect memory and runtime predictability.
