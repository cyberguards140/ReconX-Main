# STAGE 45 — Unit Test Report

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Observed Stage 45 Suite Execution

Command: `PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit/test_stage45_*.py -v -s`
Result: **`8 passed, 0 failed, 0 skipped, 2 warnings in 17.64s`**.
Covered: completeness & scope guards, disappearance/source-failure/reappearance, A–H semantic & content-hash diffing, Stage 7 bridge & host DB reconstruction, 64-parameter precedence & Dashboard parity, security/FK/RBAC & tracemalloc benchmarks.
