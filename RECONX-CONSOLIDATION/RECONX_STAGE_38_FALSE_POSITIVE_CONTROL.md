# ReconX Stage 38 — False-Positive Control Report

## 1. Non-Destructive Override Architecture

Implemented across `models.py` (`FalsePositiveOverride`, `FalsePositiveAction`), `correlator.py`, `service.py`, `persistence.py`, CLI (`fp-reject`, `fp-list`), API (`POST/GET /sessions/{id}/false-positives`), and Dashboard V2 (`Reject FP` button + `False Positives` tab):

- **Supported Override Actions (`FalsePositiveAction`):**
  1. `reject_detection` — sets `is_false_positive=True`, `detection_state=REJECTED_FALSE_POSITIVE`.
  2. `reject_evidence` — flags `TechEvidenceRecord.is_rejected=True` while preserving the record.
  3. `exclude_rule` — ignores a specific noisy `rule_id` within `correlator.py`.
  4. `correct_alias` — overrides `canonical_name`.
  5. `correct_category` — overrides `category`.
  6. `adjust_confidence` — clamps confidence `[0.0, 1.0]`.
- **Evidence Preservation Guarantee:** Verified in `test_stage38_false_positives_rules_and_history_diff` — rejecting a detection preserves 100% of raw `evidence_records`, hides the rejected detection from default `query_detections(...)` queries (`include_false_positives=False`), and exposes it cleanly when `include_false_positives=True`.
- Controlled globally via `enable_false_positive_filtering`.
