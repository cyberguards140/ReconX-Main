# STAGE 47 — Stage 46 Attack Surface Graph Explorer Integration

**Stage:** Stage 47 — Repository Intelligence, Exposed Metadata Discovery & Source Code Exposure Analysis  
**Engine Version:** `47.1.0`  
**Alembic Revision:** `p400_38` (`down_revision=p400_37`)  
**Date:** 2026-11-29  

---

## Summary

Extended `GraphProjectionType` (`repository_intelligence`), `PROJECTION_EDGE_CATEGORIES`, `PROJECTION_NODE_CATEGORIES`, and `UnifiedGraphDataSource.load_unified_graph` to overlay `repo_records` and `repo_correlations` as non-destructive graph nodes and `repository` edges.

## Observed Metrics Snapshot

- **Stage 47 Suite:** `7 passed, 0 failed` (`9.61s`)
- **Cross-Stage Suite:** `78 passed, 0 failed` (`100.78s`)
- **Parameter Registry Schema:** `repo_intel` (`53` total / `38` booleans / `15` non-booleans / `5` mandatory guards)
- **Scale Benchmark:** `65` repos & `900` deps in `828.31 ms` (`4571.65 KB` peak)
