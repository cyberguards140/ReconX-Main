# STAGE 47 — Stage 47 Feature Coverage Matrix

**Stage:** Stage 47 — Repository Intelligence, Exposed Metadata Discovery & Source Code Exposure Analysis  
**Engine Version:** `47.1.0`  
**Alembic Revision:** `p400_38` (`down_revision=p400_37`)  
**Date:** 2026-11-29  

---

## Summary

Covers URL extraction/canonicalization (`normalizer.py`), 18 manifests/lockfiles (`manifests.py`), build/sourcemap discovery (`discovery.py`), 4-tier exposure classification (`classifier.py`), secret redaction + SSRF/XXE/traversal (`security.py`), Stage 40 providers (`providers.py`), correlations/history/graph, exports, CLI, API & Dashboard V2.

## Observed Metrics Snapshot

- **Stage 47 Suite:** `7 passed, 0 failed` (`9.61s`)
- **Cross-Stage Suite:** `78 passed, 0 failed` (`100.78s`)
- **Parameter Registry Schema:** `repo_intel` (`53` total / `38` booleans / `15` non-booleans / `5` mandatory guards)
- **Scale Benchmark:** `65` repos & `900` deps in `828.31 ms` (`4571.65 KB` peak)
