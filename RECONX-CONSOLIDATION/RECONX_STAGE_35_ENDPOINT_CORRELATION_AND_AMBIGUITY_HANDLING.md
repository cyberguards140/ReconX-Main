# ReconX Stage 35 — Endpoint Correlation & Ambiguity Handling Report

## 1. Conservative Matching Hierarchy (`SchemaEndpointCorrelator`)

`src/reconx/core/api_schema/correlator.py` correlates Stage 35 normalized operations with Stage 34 `ApiEndpoint` records:
1. `exact_match` (0.98): Canonical normalized paths match cleanly + compatible host + HTTP method present in Stage 34 observed/declared/inferred methods.
2. `strong_normalized_match` (0.94): Combined server `base_url` path prefix + operation path equals Stage 34 full path + compatible host & HTTP method.
3. `path_template_match` (0.86): Segment-by-segment alignment treating `{param}` templates cleanly across concrete/templated Stage 34 segments.
4. `host_base_path_match` (0.82): Segment alignment across combined server base path and Stage 34 endpoint without template divergence.
5. `method_mismatch` (0.68–0.72): Path aligns strongly, but documented method conflicts with observed/declared Stage 34 methods.
6. `partial_match` (0.48–0.60): Version-prefix-stripped similarity (e.g., `/v1/items` vs `/items`).

## 2. Strict Ambiguity Non-Merge Guarantee

When multiple Stage 34 endpoints score within `0.03` of the top candidate score (for example, versionless `/ambig` vs both `/v1/ambig` and `/v2/ambig`), Stage 35 **never auto-merges** them:
- Records `CorrelationClassification.AMBIGUOUS_MATCH`.
- Populates `candidate_matches` with every tied endpoint ID, canonical path, method, and confidence score so analysts resolve ambiguity transparently.

## 3. Parameter & Auth Discrepancy Inspection

For matched operations, Stage 35 detects observed Stage 34 query/path parameters absent from the spec (`observed_undocumented_param:<name>`), required spec parameters missing from observations (`doc_required_param_unobserved:<name>`), and `auth_discrepancy` mismatches.
