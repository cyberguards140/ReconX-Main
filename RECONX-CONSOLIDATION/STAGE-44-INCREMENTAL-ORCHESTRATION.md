# STAGE 44 — Incremental Correlation & Orchestration

Implemented in [service.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/service.py) (`CorrelationService.run_correlation_async` & `run_correlation`):
- Supports targeted runs (`target_scope`, `entity_focus`, `app_focus`, `rule_groups`, `enabled_rules`), dry-run candidate previews (`dry_run = True`), checkpointing (`corr_checkpoints`), resume (`resume_job_id`), cancellation (`cancel_job`), bounded backfill (`max_backfill_records <= 5000`), and per-rule error isolation (`corr_errors`) without requiring Redis/Celery or modifying existing ReconX workflow engines.
