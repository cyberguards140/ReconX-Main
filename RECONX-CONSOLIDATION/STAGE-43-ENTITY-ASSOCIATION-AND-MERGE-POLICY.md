# STAGE 43 — Reversible Entity Association & Merge Policy

**Implementation:** [merger.py](file:///data/home/Downloads/ReconX/src/reconx/core/deduplication/merger.py) (`DeterministicMerger`) & [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/deduplication/persistence.py)

---

## 1. Zero-Deletion Default Policy

Physical source observation deletion is strictly prohibited (`forbid_destructive_obs_deletion=True`). Duplicates create links in `dedup_entity_associations` (`association_state=active`) pointing multiple immutable `dedup_raw_observations` rows to one `canonical_id`.

## 2. Deterministic Survivor Selection Policies

- `highest_confidence_then_oldest` *(default)*: compares `(identity_confidence, distinct_source_count, -first_observed_at, canonical_id)` — never random row order.
- `most_sources_then_lexicographic`
- `lexicographic_canonical_id`

## 3. Confirmation-Gated Manual Merge & Full Rollback (`reverse_merge_decision`)

1. `preview_manual_merge(left_id, right_id)` computes matching/conflicting attributes, deterministic survivor, combined observations & reversible impact summary.
2. `confirm_manual_merge(..., confirm=True)` requires explicit `confirm=True` (otherwise `PermissionError` -> API HTTP `403`). Stores complete `survivor_before`, `absorbed_before`, `reassigned_raw_obs_ids`, and `alias_id` inside `dedup_decisions.rollback_payload_json` + writes `IdentityAliasRecord` and `AssociationHistoryRecord`.
3. `rollback_decision(decision_id)` restores both prior entity states atomically, rebinds observations back to the restored entity, deactivates the merged alias, and appends `split_rollback` history (`test_stage43_similarity_candidate_never_automerge_manual_merge_and_rollback` verified!).
