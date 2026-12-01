# ReconX Stage 38 — Historical Technology Intelligence

## 1. Snapshot Determinism & Diffing (`src/reconx/core/tech_intel/history.py`)

- **Canonical SHA-256 Digest (`TechnologyHistoryTracker.build_digest`)**: Serializes every active detection keyed by `"{application}::{tech_id}"` (capturing `canonical_name`, `category`, `version_summary`, `detection_state`, `confidence`, `evidence_sources`, `is_third_party`, and `rule_version`) into sorted deterministic JSON (`TechSnapshot.content_sha256`).
- **Rule-Version Awareness:** Tracks `rule_catalogue_version` (`3.8.0` base -> incremented cleanly upon JSON rule imports). When `baseline.rule_catalogue_version != current.rule_catalogue_version`, `compare_snapshots` sets `TechDiffReport.rule_version_changed = True` and emits `TechChangeRecord(change_type=TechChangeType.RULE_UPDATED)` so researchers can distinguish genuine target stack drift from rule-catalogue upgrades.
- **Tracked Delta Types (`TechChangeType`):** `ADDED`, `NO_LONGER_OBSERVED`, `VERSION_CHANGED`, `RECLASSIFIED`, `CONFIDENCE_CHANGED`, `RULE_UPDATED`, `EVIDENCE_SOURCE_CHANGED`, `HISTORICAL_ONLY`.
- Persisted across `tech_intel_snapshots` and `tech_intel_changes`, queryable via CLI (`reconx tech-intel diff`), REST (`POST /api/v1/tech-intel/diff`), and Dashboard V2's `History & Diff` tab.
