# STAGE 49 — DAG Planner & Evidence Freshness Reuse

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PASS`  

---

`DependencyAwarePlanner` (`src/reconx/core/unified_workflow/planner.py`) performs Kahn's topological wave construction, duplicate ID/missing dependency/cycle detection (`DependencyCycleError`), capability toggle checking, external provider consent gating, and TTL-based `EvidenceFreshnessState` classification (`reused_existing`, `newly_collected`, `partially_refreshed`, `failed_refresh`, `not_refreshed`, `expired_stale`).
