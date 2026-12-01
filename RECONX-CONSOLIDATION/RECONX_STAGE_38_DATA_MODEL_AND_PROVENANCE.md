# ReconX Stage 38 — Data Model and Provenance

## 1. Pydantic V2 Schemas (`src/reconx/core/tech_intel/models.py`)

- **Core Enums:** `TechCategory` (15 values), `TechEvidenceSource` (23 values), `RuleMatchingMethod` (15 values), `VersionPrecision` (5 values), `TechDetectionState` (9 values), `TechScopeLevel` (7 values), `ConflictKind` (4 values), `FalsePositiveAction` (6 values), `TechChangeType` (8 values), `ConfigValueSource` (4 values).
- **Entity & Provenance Models:**
  - `TechIdentity`: canonical `tech_id`, `canonical_name`, `vendor`, `category`, `aliases`, `is_builtin`, `is_third_party_integration`.
  - `TechRule`: `rule_id`, `technology_name`, `evidence_source`, `matching_method`, `header_name`, `pattern`, `version_pattern`, `confidence_weight`, `rule_version`, `spoofable`, `false_positive_notes`, `documentation`.
  - `TechEvidenceRecord`: `evidence_id`, `rule_id`, `rule_version`, `source_stage`, `evidence_source`, `matching_method`, `source_location` (query-redacted), `matched_pattern`, `raw_excerpt_redacted`, `extracted_version`, `version_precision`, `confidence_contribution`, `is_spoofable_signal`, `is_rejected`.
  - `TechVersionRecord`, `TechScopeAssociation`, `TechConflictRecord`, `FalsePositiveOverride`, `TechDetectionRecord`, `TechSnapshot`, `TechChangeRecord`, `TechDiffReport`, `TechIntelConfig`, `TechIntelSession`.
