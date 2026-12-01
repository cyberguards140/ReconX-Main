# STAGE 46 — Performance Test Report

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Observed Scale & Memory Benchmark Summary (`S46_BENCH_JSON`)

| Scenario | Elapsed (ms) | Peak Memory (KB) | Result |
|---|---:|---:|---|
| Bounded Query (600 nodes / 1,200 edges) | 604.61 | 11165.0 | Bounded to 250 nodes / 247 edges (`truncated=True`) |
| Bounded Path Search (depth<=4) | 551.96 | 10316.4 | Returned 4 paths |
| Export All 5 Formats (json, csv_edges, graphml, md, html) | 5150.4 | 11797.9 | Zero timeouts, secrets scrubbed |
