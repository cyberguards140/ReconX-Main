# STAGE 47 — Takeover & Dependency Audit

**Stage:** Stage 47 — Repository Intelligence, Exposed Metadata Discovery & Source Code Exposure Analysis  
**Engine Version:** `47.1.0`  
**Alembic Revision:** `p400_38` (`down_revision=p400_37`)  
**Date:** 2026-11-29  

---

## Summary

Verified Alembic head `p400_37` at takeover, zero pre-existing `repo_*` tables in `reconx.db`, Stage 32 (`SourceMapReferenceAuditor`, `BuildManifestDetector`), Stage 26 (`JavaScriptIntelligenceEngine`), Stage 40 (`ExternalIntelCache`, `QuotaRateLimitManager`, `ExternalProviderRegistry` keeping existing 28-provider contract intact), Stage 43/44/45 SQLite tables, and Stage 46 Graph Explorer integration targets.

## Observed Metrics Snapshot

- **Stage 47 Suite:** `7 passed, 0 failed` (`9.61s`)
- **Cross-Stage Suite:** `78 passed, 0 failed` (`100.78s`)
- **Parameter Registry Schema:** `repo_intel` (`53` total / `38` booleans / `15` non-booleans / `5` mandatory guards)
- **Scale Benchmark:** `65` repos & `900` deps in `828.31 ms` (`4571.65 KB` peak)
