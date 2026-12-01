# STAGE 45 — Historical Comparison Test Report

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Deterministic Diffing & Idempotency

Verified semantic DNS set normalization, TTL jitter suppression, volatile header exclusion, SHA-256 `content_hash` vs URL separation, source-map additions/removals, API param/schema diffs, Stage 41 EOL lifecycle shifts, CDN/TLS shifts, Stage 44 edge evolution, idempotent re-comparison (`0` duplicate rows), and reversible change assessment logs.
