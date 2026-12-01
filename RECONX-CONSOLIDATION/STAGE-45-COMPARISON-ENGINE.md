# STAGE 45 — Comparison Engine

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Compatibility & Idempotency

`SnapshotComparisonEngine` enforces strict target/workspace/scope compatibility before computing deltas. When `idempotent_comparisons=True`, repeated diffs over the exact same `(baseline_snapshot_id, current_snapshot_id, engine_version, policy, priority_profile)` hash deterministically to the same `comparison_id` and emit zero duplicate database rows.

## Bounded Change Intervals

Change events record `[baseline.collection_ended_at, current.collection_started_at]` as `change_interval_start` .. `change_interval_end` rather than fabricating exact occurrence timestamps between scans.
