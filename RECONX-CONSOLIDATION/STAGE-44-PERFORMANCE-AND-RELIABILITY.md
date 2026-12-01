# STAGE 44 — Performance & Reliability Report

Measured directly inside `test_scale_latency_and_tracemalloc_benchmarks` (`task-5091`) and live-copy DB correlation:

| Benchmark / Workload | Elapsed Wall Time | Peak Traced Memory (`tracemalloc`) | Notes |
|---|---:|---:|---|
| Correlate `300` mixed DNS/Web facts | `2,261.1 ms` | `6,252.9 KB` | Full rule evaluation, conflict checks, scoring, snapshot & persistence |
| Idempotent re-correlation (`300` facts) | `2,335.41 ms` | `9,650.4 KB` | Zero duplicate relationships created (`relationships_created == 0`) |
| Bounded BFS neighborhood traversal | `62.61 ms` | `3,151.9 KB` | `max_depth=2`, `max_nodes<=80`, `max_edges<=150` |
| Multi-format export (JSON+CSV+MD+HTML) | `466.04 ms` | `4,690.5 KB` | Secret-redacted, CSV-safe, XSS-escaped |
| Live copy `reconx.db` (`2,500` inputs) | `< 15s` | — | `801` relationships created, `2` conflicts, `0` errors across `13` rules |

Reliability safeguards verified: checkpointed rule loops (`corr_checkpoints`), cancellation (`cancel_job`), resume (`resume_job_id`), and isolated per-rule fault capture (`corr_errors`).
