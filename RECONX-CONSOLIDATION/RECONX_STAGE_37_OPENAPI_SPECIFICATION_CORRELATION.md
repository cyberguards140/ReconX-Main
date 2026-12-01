# ReconX Stage 37 — OpenAPI Specification Correlation Report

## 1. Integration with Stage 35 (`api_schema_service`)
When `enable_spec_correlation=True` and `enable_spec_operation_matching=True`:
- `StageCommunicationIngestor` ingests `NormalizedSpecDocument.operations` and `servers` from Stage 35 sessions matching the target scope boundary (or an explicit `stage35_session_id`).
- `CommunicationRelationshipMatcher` pre-indexes operations into `spec_by_path` and `spec_tmpl_by_len` for O(1) lookup by cleaned path or path-parameter template (`/v1/orders/{id}`).
- Matched relationships record `spec_operation_id` (e.g. `listUsers`), promote normalized matches to `RelationshipClassification.SPECIFICATION_CORRELATED_MATCH` when no stronger Stage 34 exact match exists, or retain static provenance (`EvidenceState.STATIC_REFERENCE_DISCOVERED` / `SPEC_RELATIONSHIP_DOCUMENTED`) while appending `"Documented in Stage 35 spec operation '<op_id>'"` to `supporting_evidence`.

## 2. Unreferenced Operation Auditing
Any documented Stage 35 `NormalizedOperation` not reached by any frontend asset is explicitly logged in `unmatched_orphans` as `UnmatchedKind.UNREFERENCED_SPEC_OPERATION` with `PossibleExplanation.BACKEND_ONLY_ENDPOINT` and `EvidenceState.SPEC_RELATIONSHIP_DOCUMENTED`.
