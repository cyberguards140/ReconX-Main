# STAGE 45 — Historical Reconciliation & Backfill

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Bounded, Checkpointed, Never Auto-Run Backfill

`HistoricalEvolutionService.run_backfill()` is strictly opt-in (`auto_backfill_on_startup=False` default), supports `dry_run=True` preview (`dry_run_backfill`), enforces `max_backfill_records` cap, persists `hist_jobs`, `hist_checkpoints`, and `hist_errors`, supports `--resume`, and exposes safe cancellation (`cancel_job`).
