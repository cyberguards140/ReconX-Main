# STAGE 45 — Snapshot Management

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Point-in-Time Snapshot Assembly

`SnapshotAssembler` (`src/reconx/core/evolution/snapshots.py`) builds both explicitly submitted snapshots and DB-reconstructed snapshots (`reconstruct_from_host_db`), stamping deterministic snapshot-scoped primary keys (`se_id`, `sr_id`, `ss_id`) and SHA-256 content digests (`content_digest`) so re-using entity payloads across snapshots never collides on primary keys.

## Persistence & Retrieval

Snapshots persist across `hist_snapshots`, `hist_snapshot_entities`, `hist_snapshot_relationships`, and `hist_snapshot_sources`, inspectable via CLI `reconx evolution snapshots` / `snapshot-detail`, API `GET /api/v1/evolution/snapshots`, and Dashboard V2's Snapshots & Completeness sub-tab.
