# STAGE 45 — Historical Timelines & Timestamp Separation

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Three Distinct Time Axes

`hist_entity_timelines` and `get_entity_timeline()` strictly separate: (1) `observed_at` (when evidence occurred), (2) `collected_at` (when ReconX collected the snapshot), and (3) `assessed_at` (when comparison/change classification ran), alongside `reappearance_count`, `presence_history`, and contributing `sources`.
