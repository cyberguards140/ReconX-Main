# STAGE 47 — Database Schema & Alembic Migration Lifecycle

**Stage:** Stage 47 — Repository Intelligence, Exposed Metadata Discovery & Source Code Exposure Analysis  
**Engine Version:** `47.1.0`  
**Alembic Revision:** `p400_38` (`down_revision=p400_37`)  
**Date:** 2026-11-29  

---

## Summary

Revision `p400_38` (`down_revision=p400_37`) creates 10 `repo_*` tables (`repo_records`, `repo_references`, `repo_manifests`, `repo_dependencies`, `repo_build_artifacts`, `repo_exposure_assessments`, `repo_correlations`, `repo_history_events`, `repo_jobs`, `repo_audit_logs`) with CASCADE foreign keys and uniqueness constraint `uq_repo_ws_canonical_url`. Copy-DB upgrade/downgrade/upgrade passed; live `alembic current` confirms `p400_38 (head)` without altering pre-existing tables.

## Observed Metrics Snapshot

- **Stage 47 Suite:** `7 passed, 0 failed` (`9.61s`)
- **Cross-Stage Suite:** `78 passed, 0 failed` (`100.78s`)
- **Parameter Registry Schema:** `repo_intel` (`53` total / `38` booleans / `15` non-booleans / `5` mandatory guards)
- **Scale Benchmark:** `65` repos & `900` deps in `828.31 ms` (`4571.65 KB` peak)
