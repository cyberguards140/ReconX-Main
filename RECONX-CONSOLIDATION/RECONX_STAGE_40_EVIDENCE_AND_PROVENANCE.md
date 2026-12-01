# ReconX Stage 40 — Evidence & Provenance Integrity Report

**Source:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/models.py) (`ExternalEvidenceRecord`), [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/correlator.py) (`EvidenceProvenanceType.SOURCE_REPORTED`), & `ext_provider_evidence`

---

## 1. Provenance Preservation Mechanisms
- Every normalized `ExternalIntelResult` emits a linked `ExternalEvidenceRecord` foreign-keyed (`result_id -> ext_intel_records.result_id ON DELETE CASCADE`) tracking:
  - `provider_id`, `source_category`, `query_summary`
  - Redacted `raw_reference` (secrets stripped from URL/query parameters)
  - Optional redacted `raw_retained_excerpt` (`[:400]` redacted via `redact_secrets_from_text`, strictly suppressed when `store_raw_response_where_permitted=False` OR provider `retention_policy == NO_RAW_RETENTION`)
  - `retention_policy`, `authorization_context="authorized_scope_explicit"`, `recorded_at`.
- **Stage 22 Relationship Graph Integration:** Nodes & edges generated from external intelligence strictly carry `EvidenceProvenanceType.SOURCE_REPORTED` and metadata `{"source": f"stage40:{provider_id}"}`, ensuring zero confusion with direct `ACTIVE_OBSERVED` or `PASSIVE_OBSERVED` ReconX scans.
- **FK Integrity on Deduplication:** In [service.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/service.py), evidence records are filtered cleanly to surviving deduplicated `result_id`s before batched SQLite commit, guaranteeing zero FK violations under `PRAGMA foreign_keys=ON`.
