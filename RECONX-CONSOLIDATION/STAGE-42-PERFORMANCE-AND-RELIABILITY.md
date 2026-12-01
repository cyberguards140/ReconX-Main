# STAGE 42 — Performance, Memory & Concurrency Report

**Benchmark Runner:** `test_stage42_real_measured_benchmarks` (`tracemalloc` + `time.perf_counter`, real host SQLite session persistence)

---

## 1. Measured Real-Host Benchmarks (`task-4482`)

| Benchmark Operation | Measured Latency (`ms`) | Traced Peak Memory (`KB`) | Budget / Result |
|---|---:|---:|---|
| **Full Ecosystem Health Audit (`72` tools + `14` dep checks + `35` providers + SQLite persistence)** | **`882.25 ms`** | **`3,569.6 KB`** (~`3.5 MB`) | `< 15,000 ms` budget — **PASS** |
| **`100x` Multi-Path Executable Discovery Sweeps (`python3`)** | **`1,552.38 ms`** (`15.5 ms/sweep`) | **`650.6 KB`** | `< 3,000 ms` budget — **PASS** |
| **Diagnostic Session Cancellation Roundtrip (`SQLite update`)** | **`67.89 ms`** | **`645.9 KB`** | Sub-100 ms — **PASS** |
| **Longitudinal Session Diff Comparison (`baseline` vs `current`)** | **`0.18 ms`** | **`3.0 KB`** | Sub-millisecond — **PASS** |

---

## 2. Reliability & Concurrency Safeguards

- `asyncio.Semaphore(max(1, config.max_concurrency))` bounds parallel worker thread checks (`asyncio.to_thread`) without exhausting host FDs.
- Individual subprocess checks enforce strict `check_timeout_seconds` (`3.0s` default); verified `0.5s` timeout on a hanging mock `sleep 5` `nmap` binary cleanly sets `VERSION_DETECTION_FAILED` on `nmap` while sibling `openssl` still evaluates `HEALTHY`.
- Output truncation caps captured bytes cleanly at `max_output_bytes` (`16384` default) with SHA-256 hash verification.
