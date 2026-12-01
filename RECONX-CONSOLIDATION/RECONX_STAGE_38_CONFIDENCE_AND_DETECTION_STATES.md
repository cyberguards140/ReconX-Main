# ReconX Stage 38 — Confidence and Detection States

## 1. Implemented States (`TechDetectionState` Enum)

Implemented deterministically in `correlator.py:192–215`:

1. `confirmed_explicit`: `len(unique_sources) >= 2` with explicit disclosed version or `conf >= 0.90`, OR single non-spoofable rule `>= 0.85` (e.g., JS banner `React v18.2.0` + HTML signal).
2. `strongly_supported`: Corroborated by `>= 2` distinct independent evidence sources (`conf < 0.90`).
3. `supported`: Single non-spoofable moderate-weight source (`0.60 <= conf < 0.85`).
4. `weak_indication`: `conf < 0.60` OR `all_spoofable` (header-only signal without non-header corroboration; capped at `0.72`).
5. `conflicting`: `len(distinct_versions) > 1` under `PRESERVE_CONFLICTING_CANDIDATES`.
6. `rejected_false_positive`: Researcher applied `FalsePositiveAction.REJECT_DETECTION`.
7. `insufficient_evidence`: All backing evidence rejected.
8. `ambiguous` / `historical_only`: Enum states available for cross-snapshot comparison and ambiguous classification.

Every `TechDetectionRecord` carries a human-readable `confidence_explanation` summarizing matched count, source stages, rules used, spoofability warnings, conflicts, and override annotations.
