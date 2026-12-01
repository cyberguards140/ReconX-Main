# STAGE 47 — Security, Redaction, SSRF, Traversal & RBAC Test Report

**Stage:** Stage 47 — Repository Intelligence, Exposed Metadata Discovery & Source Code Exposure Analysis  
**Engine Version:** `47.1.0`  
**Alembic Revision:** `p400_38` (`down_revision=p400_37`)  
**Date:** 2026-11-29  

---

## Summary

`test_stage47_security_and_scale.py` verified zero raw synthetic test secrets in memory/SQLite/JSON/CSV/Markdown/HTML, salted HMAC `fp_` fingerprints, false-positive suppression, SSRF/path-traversal/XXE/CSV-formula/HTML-XSS defenses, and 401/403/200 FastAPI RBAC isolation.

## Observed Metrics Snapshot

- **Stage 47 Suite:** `7 passed, 0 failed` (`9.61s`)
- **Cross-Stage Suite:** `78 passed, 0 failed` (`100.78s`)
- **Parameter Registry Schema:** `repo_intel` (`53` total / `38` booleans / `15` non-booleans / `5` mandatory guards)
- **Scale Benchmark:** `65` repos & `900` deps in `828.31 ms` (`4571.65 KB` peak)
