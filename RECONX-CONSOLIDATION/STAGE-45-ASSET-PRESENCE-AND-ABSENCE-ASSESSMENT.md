# STAGE 45 — Asset Presence & Absence Assessment

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Not Observed != Deleted

`PresenceAndAbsenceEvaluator` (`src/reconx/core/evolution/presence.py`) models `11` `PresenceState` states: `present`, `newly_observed`, `previously_observed`, `not_observed_latest`, `potentially_absent`, `confirmed_absent`, `collection_incomplete`, `source_unavailable`, `scope_changed`, `reappeared`, and `unknown`.

## Source Failure vs Multi-Run Absence & Reappearance

- Unavailable source tool (e.g. `nmap` missing in Stage 42) or rate-limited provider classifies missing ports/records as `source_unavailable` (`SOURCE_UNAVAILABLE_UNCERTAIN`).
- Partial/failed/disabled-capability snapshots yield `collection_incomplete` (`COLLECTION_INCOMPLETE_UNCERTAIN`).
- Under `conservative_multi_run` / `strict_complete_only`, consecutive complete non-observations escalate cleanly (`potentially_absent` -> `confirmed_absent`) without purging historical evidence.
- Reappearance links back to the original Stage 43 `canonical_id` while preserving prior absence records in `hist_presence_records`.
