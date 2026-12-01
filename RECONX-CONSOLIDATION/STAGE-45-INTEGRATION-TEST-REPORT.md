# STAGE 45 — Integration Test Report

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Cross-Stage Suite & Live Copy Verification

- Cross-stage pytest run (`task-5434`): **`187 passed, 1 pre-existing legacy failure in 167.67s`** spanning Stages 5, 7, 22, 27, 38–45, remediation verification, and Alembic migration tests.
- Live `reconx.db` copy reconstruction & diff: reconstructed **`491`** entities cleanly, flagged `httpx` unavailable from Stage 42 (`incomplete_source_failure`), and cleanly detected `+1` new API endpoint with `0` false missing entities.
