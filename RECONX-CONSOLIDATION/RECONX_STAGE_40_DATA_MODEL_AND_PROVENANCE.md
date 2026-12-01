# ReconX Stage 40 — Data Model & Provenance Specification

**Source:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/models.py) (559 lines)

---

## 1. Primary Pydantic v2 Entities
- **Enumerations:** `ProviderCategory` (8 categories), `QueryType` (12 types), `AuthScheme` (7 auth modes), `ProviderSuitability` (6 tiers), `ProviderHealthState` (9 states), `QuotaSourceType` (3 types), `CircuitState` (`closed`, `open`, `half_open`), `CacheRetentionPolicy` (4 retention tiers), `ConflictKind` (8 conflict types), `ConfigValueSource` (4 tri-state origins), `ExtChangeType` (6 delta types).
- **Provider & Vault Models:** `ProviderCapabilitySpec`, `ProviderProfile`, `CredentialRef` (strictly non-secret preview metadata), `QuotaStatus`.
- **Planning, Execution & Provenance:** `PrivacyDisclosureRecord`, `QueryPlanItem`, `QueryPlan`, `QueryExecutionRecord`, `ExternalIntelResult`, `ExternalEvidenceRecord`.
- **Correlation, Drift & Config:** `ExternalCorrelationRecord`, `ExternalConflictRecord`, `CacheEntry`, `ExternalSnapshot`, `ExternalChangeRecord`, `ExternalDiffReport`, `ExternalIntelConfig`, `ExternalIntelSession` (including `@computed_field summary_counts`).

## 2. Provenance Guarantees
- Every `ExternalIntelResult` preserves exact upstream identifiers (`provider_id`, `api_version`, `transformation_version`, `original_entity_ref`), non-numeric confidence explanations (`provider_confidence_semantics`), and transparent `limitations`, cleanly audited in [test_stage40_external_intel.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage40_external_intel.py).
