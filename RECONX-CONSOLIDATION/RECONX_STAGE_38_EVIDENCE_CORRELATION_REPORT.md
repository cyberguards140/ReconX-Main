# ReconX Stage 38 — Evidence Correlation Report

## 1. Anti-Inflation Correlation (`TechnologyCorrelator.correlate`)

Defined in `src/reconx/core/tech_intel/correlator.py`:

- **Bucketing Key:** `(app_origin, tech_id)` when `enable_evidence_correlation=True` (falls back to per-signal unmerged buckets `(app_origin, f"{tech_id}::{evidence_id}")` when toggled OFF).
- **Duplicate Signal Guard (`DuplicateEvidencePolicy.DEDUP_BY_SOURCE_AND_RULE`):**
  ```python
  dkey = (ev.evidence_source.value, ev.rule_id, ev.source_location, ev.extracted_version or "")
  if dkey in b["dedup_keys"]:
      continue
  ```
  Repeated hits from the exact same rule, source type, location, and version are collapsed cleanly so redundant scans never inflate confidence.
- **Corroboration Across Independent Sources (`correlator.py:143–146`):**
  ```python
  unique_sources = {f"{e.source_stage}:{e.evidence_source.value}" for e in active_ev}
  max_w = max((e.confidence_contribution for e in active_ev), default=0.0)
  bonus = min(0.14, max(0, len(unique_sources) - 1) * 0.05)
  conf = round(min(0.99, max_w + bonus), 3)
  ```
- **Conflict Preservation:** Version contradictions (`len(distinct_versions) > 1`) preserve all `TechVersionRecord` candidates as `VersionPrecision.CONFLICTING` and emit `TechConflictRecord(conflict_kind=ConflictKind.VERSION_CONFLICT)` instead of discarding earlier observations.
