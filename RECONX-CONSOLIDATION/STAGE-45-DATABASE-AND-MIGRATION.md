# STAGE 45 — Database & Alembic Migration

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Alembic Revision `p400_36` (`15` `hist_*` Tables)

Migration `migrations/versions/p400_36_stage45_historical_comparison_evolution.py` (`down_revision='p400_35'`) creates `15` tables cleanly: `hist_attribute_deltas`, `hist_change_events`, `hist_checkpoints`, `hist_comparison_reversals`, `hist_comparison_rules`, `hist_comparisons`, `hist_entity_timelines`, `hist_errors`, `hist_graph_deltas`, `hist_jobs`, `hist_presence_records`, `hist_snapshot_entities`, `hist_snapshot_relationships`, `hist_snapshot_sources`, `hist_snapshots`.

Copy-DB verification passed full cycle `upgrade head` -> `downgrade p400_35` (`0` `hist_*` tables) -> `upgrade head` (`15` `hist_*` tables). SQLite `PRAGMA foreign_keys=ON` `ON DELETE CASCADE` verified in automated security tests.
