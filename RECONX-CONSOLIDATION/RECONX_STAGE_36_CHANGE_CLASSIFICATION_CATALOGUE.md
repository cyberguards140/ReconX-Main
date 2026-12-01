# ReconX Stage 36 — Change Classification Catalogue

## 1. Temporal Change Types (`ParameterChangeType`)

`ParameterHistoryTracker.compare_snapshots` classifies differences between baseline and current SHA-256 snapshots without over-claiming server removal:

| `ParameterChangeType` | Trigger Condition | Interpretation Policy |
|---|---|---|
| `added` | Key present in current snapshot and absent in baseline (not matched as rename) | Newly discovered/observed parameter candidate |
| `no_longer_observed` | Key previously observed (`documented=False`) and absent from current snapshot | Explicitly records `no_longer_observed_in_current_collection` — **never equates missing observation with server deletion** |
| `removed_from_current_evidence` | Documented key (`documented=True`) absent from current snapshot | Tracks removal from current evidence/spec cleanly |
| `renamed_candidate` | Removed key & added key share exact `(host, method, endpoint, location, structural_type)` when `enable_renamed_candidate_detection=True` | Heuristic rename pairing (`old_ident -> new_ident`); suppressed cleanly when toggled OFF |
| `modified` | Matching parameter changed `structural_type`, `requiredness`, `constraints`, `enum_values`, `default_value_redacted`, or `application` | Preserves before/after summaries |
| `reclassified` | Matching parameter changed `sensitivity_label` or `semantic_category` | Tracks heuristic label updates cleanly |
| `deprecated_in_docs` | `deprecated` transitioned from `False` to `True` | Spec deprecation tracking |
| `unknown_impact` | Reserved indeterminate temporal impact | Explicit unknown support |
