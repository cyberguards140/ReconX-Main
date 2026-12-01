# STAGE 45 — Remediation Backlog

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Optional Follow-Up Items

1. Add automated Playwright/Selenium smoke test clicking through `#tab-timeline` -> `#stage45HistorySection` sub-tabs against a live test FastAPI instance.
2. Update pre-existing `test_stepwise_migration_downgrade_and_reupgrade` assertions when refactoring shared legacy DB hardening tests.
3. Enrich Stage 45 host DB reconstruction with Stage 41 `tl_assessments` join for cached historical lifecycle transitions on reconstructed runs.
