# STAGE 47 — Repository URL Discovery & Multi-Platform Canonicalization

**Stage:** Stage 47 — Repository Intelligence, Exposed Metadata Discovery & Source Code Exposure Analysis  
**Engine Version:** `47.1.0`  
**Alembic Revision:** `p400_38` (`down_revision=p400_37`)  
**Date:** 2026-11-29  

---

## Summary

`normalizer.py` extracts `https://`, `http://`, `git+https://`, `ssh://`, and `git@host:org/repo.git` strings and normalizes GitHub (including `raw.githubusercontent.com`, `api.github.com`, `gist.github.com`), GitLab nested subgroups, Bitbucket, Codeberg, SourceHut, and configurable self-hosted Git instances while preserving fork vs upstream identity and branch/tag/commit/file/release/docs reference types.

## Observed Metrics Snapshot

- **Stage 47 Suite:** `7 passed, 0 failed` (`9.61s`)
- **Cross-Stage Suite:** `78 passed, 0 failed` (`100.78s`)
- **Parameter Registry Schema:** `repo_intel` (`53` total / `38` booleans / `15` non-booleans / `5` mandatory guards)
- **Scale Benchmark:** `65` repos & `900` deps in `828.31 ms` (`4571.65 KB` peak)
