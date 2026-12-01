# ReconX Stage 37 — Evidence Separation Audit

## 1. Non-Conflation Rules Enforced
1. **Static vs Observed**: Static JS extraction (`EvidenceState.STATIC_REFERENCE_DISCOVERED`) never masquerades as runtime HTTP traffic (`HTTP_COMMUNICATION_OBSERVED`). When Stage 24 corroborates the same `(host, path)`, Stage 37 preserves `STATIC_REFERENCE_DISCOVERED` and appends `"Corroborated by N Stage 24 HTTP observation(s)"` to `supporting_evidence`.
2. **Client Config vs Call Sites**: Client instantiation (`axios.create({ baseURL })`) keeps `EvidenceState.CLIENT_CONFIG_DISCOVERED` separate from call invocations (`STATIC_REFERENCE_DISCOVERED`).
3. **Spec-Documented vs Frontend-Called**: OpenAPI-derived corroboration tracks `spec_operation_id`, while uncalled spec operations remain `UnmatchedKind.UNREFERENCED_SPEC_OPERATION` (`SPEC_RELATIONSHIP_DOCUMENTED`), never fabricated into JS call links.
4. **Missing Today != Deleted**: Temporal diffs emit `CommunicationChangeType.NO_LONGER_OBSERVED` (`"no_longer_observed_in_current_evidence"`), never asserting server-side endpoint removal.
