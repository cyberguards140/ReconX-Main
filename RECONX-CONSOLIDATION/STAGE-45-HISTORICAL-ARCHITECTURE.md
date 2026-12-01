# STAGE 45 — Historical Architecture

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Six-Concept Separation

`src/reconx/core/evolution/models.py` enforces strict domain boundaries across: (1) **Canonical Entity** (Stage 43 `canonical_id`), (2) **Observation** (immutable evidence reference), (3) **Collection Snapshot** (`SnapshotRecord` + `SnapshotSourceStatus` recording execution completeness), (4) **Historical State** (`SnapshotEntityEntry`, `SnapshotRelationshipEntry`), (5) **Change Event** (`ChangeEventRecord` + `AttributeDeltaRecord` + bounded interval), and (6) **Comparison Assessment** (`ComparisonResultRecord` + reversible `hist_comparison_reversals`).

## Deterministic Pipeline

Every comparison follows a deterministic 15-step workflow inside `SnapshotComparisonEngine.compare`: snapshot ID & scope verification -> completeness qualification -> category filtering -> presence/absence/reappearance evaluation -> semantic attribute & SHA-256 content-hash comparison -> Stage 44 relationship delta analysis -> non-vulnerability prioritization -> bounded interval computation -> graph delta generation -> idempotent persistence.
