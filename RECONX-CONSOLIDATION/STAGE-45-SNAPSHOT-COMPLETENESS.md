# STAGE 45 — Snapshot Completeness

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## 7 Explicit Completeness States

Supported `SnapshotCompleteness` values: `complete, partial, failed, interrupted, cancelled, incomplete_source_failure, not_comparable`.

`evaluate_completeness()` guarantees that unavailable tools, rate-limited providers, timed-out sources, or errors yield `incomplete_source_failure`; disabled stages or reconstructed snapshots (`is_reconstructed=True`) yield `partial`; and `failed`, `interrupted`, `cancelled`, or `not_comparable` runs are never promoted to `complete`.

## Strict Complete-Only vs Qualified Partial Warnings

Profile `strict_complete_only` rejects non-`COMPLETE` snapshots via `verify_snapshot_compatibility()`. Default `latest_compatible_diff` permits comparison across compatible partial runs while surfacing explicit `partial_warning` status, populated `missing_sources`, and disabling formal `potentially_absent`/`confirmed_absent` claims.
