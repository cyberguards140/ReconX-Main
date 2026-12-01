# STAGE 45 — Performance & Reliability

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Observed Scale & Memory Benchmarks (`tracemalloc`)

| Benchmark Scenario | Elapsed (ms) | Peak Traced Memory (KB) | Notes |
|---|---:|---:|---|
| Capture 830 entities (400 + 430 across 2 snapshots) | 478.72 | 1124.4 | Deterministic snapshot-scoped PKs |
| Diff 400 vs 430 entities (`250` change events) | 398.49 | 3812.6 | 80 new + 50 missing + 120 attribute/hash deltas |
| Export JSON, CSV, Markdown & HTML | 214.39 | 2076.1 | Secret-redacted & formula-escaped |
