# ReconX Stage 37 — HTTP Observation Correlation Report

## 1. Passive Stage 24 Corroboration (`enable_http_observation_correlation`)
Stage 37 accepts `HttpResponseObservation` records passed into `build_communication_map(..., http_observations=...)` without issuing any active requests or replaying traffic:
- Indexed by `(normalized_host, cleaned_path)` in `http_obs_index`.
- When a static JS call site (`EvidenceState.STATIC_REFERENCE_DISCOVERED`) resolves to an observed URL/path:
  - Its primary `evidence_state` **remains `STATIC_REFERENCE_DISCOVERED`** (provenance is never silently rewritten).
  - Appends `"Corroborated by N Stage 24 HTTP observation(s)"` to `supporting_evidence` and adds `+0.02` confidence bonus (capped at `0.99`).
- When an `HttpResponseObservation` exists with no JS call site or Stage 34 endpoint match, Stage 37 can record an HTTP-only relationship (`RelationshipClassification.HTTP_OBSERVED_MATCH`, `EvidenceState.HTTP_COMMUNICATION_OBSERVED`, `rules_applied=["direct_stage24_http_observation"]`).
- All URLs stored on relationships are sanitized via `redact_url_query_values`.
