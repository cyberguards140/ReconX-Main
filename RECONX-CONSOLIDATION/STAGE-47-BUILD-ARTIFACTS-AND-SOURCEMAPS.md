# STAGE 47 — Build Artifacts & Source Map Intelligence

**Stage:** Stage 47 — Repository Intelligence, Exposed Metadata Discovery & Source Code Exposure Analysis  
**Engine Version:** `47.1.0`  
**Alembic Revision:** `p400_38` (`down_revision=p400_37`)  
**Date:** 2026-11-29  

---

## Summary

`discovery.py` reuses Stage 32 `SourceMapReferenceAuditor` and `BuildManifestDetector` (`inspect_html_manifests` + `inspect_script_manifest`) alongside bundler chunk/revision heuristics (`webpackJsonp`, `__vitePreload`, `__NEXT_DATA__`), SourceMap HTTP header detection, and safe Source Map v3 JSON `sources[]` relative-path checking.

## Observed Metrics Snapshot

- **Stage 47 Suite:** `7 passed, 0 failed` (`9.61s`)
- **Cross-Stage Suite:** `78 passed, 0 failed` (`100.78s`)
- **Parameter Registry Schema:** `repo_intel` (`53` total / `38` booleans / `15` non-booleans / `5` mandatory guards)
- **Scale Benchmark:** `65` repos & `900` deps in `828.31 ms` (`4571.65 KB` peak)
