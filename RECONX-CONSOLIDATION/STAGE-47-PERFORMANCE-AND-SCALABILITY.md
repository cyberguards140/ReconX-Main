# STAGE 47 — Performance & Bounded Memory Architecture

**Stage:** Stage 47 — Repository Intelligence, Exposed Metadata Discovery & Source Code Exposure Analysis  
**Engine Version:** `47.1.0`  
**Alembic Revision:** `p400_38` (`down_revision=p400_37`)  
**Date:** 2026-11-29  

---

## Summary

Configured hard bounds via `max_repositories`, `max_manifests_per_run`, `max_manifest_bytes` (2 MiB default), `max_sourcemap_bytes` (5 MiB default), `max_dependency_rows` (5,000), and Stage 40 TTL caching (`cache_ttl_seconds=3600`). Measured `828.31 ms` / `4,571.65 KB` peak for 65 repos & 900 deps.

## Observed Metrics Snapshot

- **Stage 47 Suite:** `7 passed, 0 failed` (`9.61s`)
- **Cross-Stage Suite:** `78 passed, 0 failed` (`100.78s`)
- **Parameter Registry Schema:** `repo_intel` (`53` total / `38` booleans / `15` non-booleans / `5` mandatory guards)
- **Scale Benchmark:** `65` repos & `900` deps in `828.31 ms` (`4571.65 KB` peak)
