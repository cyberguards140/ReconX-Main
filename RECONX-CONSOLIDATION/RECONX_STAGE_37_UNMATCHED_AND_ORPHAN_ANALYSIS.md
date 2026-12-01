# ReconX Stage 37 — Unmatched & Orphan Analysis Report

## 1. Categories Tracked (`UnmatchedKind`)
1. `unmatched_frontend_ref`: Static or dynamic frontend call sites that did not match any known Stage 34 backend endpoint.
   - Dynamic/template targets -> `PossibleExplanation.DYNAMIC_REFERENCE_UNRESOLVED`
   - External domains -> `PossibleExplanation.EXTERNAL_INTEGRATION`
   - Internal paths missing backend inventory -> `PossibleExplanation.NOT_DISCOVERED`
2. `orphaned_backend_endpoint`: Stage 34 `ApiEndpoint` records never referenced by any ingested frontend asset (`matched_endpoint_ids` exclusion).
   - Labeled `PossibleExplanation.NOT_REFERENCED_IN_FRONTEND`, `EvidenceState.INFERRED_RELATIONSHIP`.
3. `unreferenced_spec_operation`: Stage 35 `NormalizedOperation` records never matched by frontend code.
   - Labeled `PossibleExplanation.BACKEND_ONLY_ENDPOINT`, `EvidenceState.SPEC_RELATIONSHIP_DOCUMENTED`.
4. `asset_without_api_refs`: Discovered frontend JS assets (`asset_id`) with zero extracted call sites (`PossibleExplanation.NOT_DISCOVERED`).

## 2. Inspection Interfaces
- CLI: `reconx app-comm unmatched <sid>` and `reconx app-comm orphans <sid> [--kind ...]`
- REST API: `/sessions/{id}/unmatched` and `/sessions/{id}/orphans`
- Dashboard V2: **Unmatched & Orphans** sub-tab.
