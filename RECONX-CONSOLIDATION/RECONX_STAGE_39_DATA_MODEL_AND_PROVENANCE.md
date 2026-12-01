# ReconX Stage 39 — Data Model & Provenance Report

**Source:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/models.py)

## 1. Provenance Preservation Guarantees
Every `InfraClassificationRecord` traces cleanly back to raw observations:
- Each evidence record (`InfraEvidenceRecord`) captures `rule_id`, `rule_version`, `source_stage` (e.g., `stage12`, `stage14`, `stage15`, `stage17`, `stage19`, `stage20`, `stage21`, `stage24`, `stage38`, `bounded_optin_validation`), `evidence_source`, `matching_method`, sanitized `source_location`, redacted `matched_pattern` / `raw_excerpt_redacted`, `confidence_contribution`, `is_spoofable`, and `observed_at`.
- `ConfigValueSource` (`not_provided`, `explicitly_off`, `explicitly_on`, `inherited_default`) records exact provenance for every boolean flag in `InfraIntelConfig.resolved_flags`.
- Overrides (`InfraOverrideRecord`) never delete underlying raw evidence records — false positives remain auditable when `include_false_positives=True`.

## 2. Limitations
- Model schemas use Pydantic v2 (`ConfigDict(extra="ignore")`) for forward compatibility with upstream Stage 12–38 DTO updates.
