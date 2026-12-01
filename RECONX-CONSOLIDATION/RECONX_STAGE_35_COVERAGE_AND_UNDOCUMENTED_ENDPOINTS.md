# ReconX Stage 35 — API Documentation Coverage & Undocumented Endpoints Report

## 1. Explicit Coverage State Accounting (`CorrelationCoverageSummary`)

Stage 35 guarantees every endpoint and specification state is classified cleanly without conflating missing docs with parse failures:
- `documented_and_observed_count`: Valid documented operations matched cleanly to Stage 34 endpoints.
- `documented_only_count`: Operations declared in discovered specifications with zero observed Stage 34 endpoints (candidates for hidden, internal, deprecated, or stale documentation).
- `undocumented_observed_count`: In-scope Stage 34 API endpoints (excluding `ApiEndpointCategory.DOCS_SPEC` and external URLs) with no matching operation in any parsed spec (shadow / undocumented API candidates).
- `ambiguous_match_count`: Multi-endpoint collisions preserved without silent merging.
- `method_mismatch_count`: Path matched with HTTP method divergence.
- `auth_discrepancy_count`: Security expectation mismatch between spec and Stage 34 inference.
- `unparsed_spec_count`: Discovered specs failing parse/validation or flagged unsupported.
- `documentation_absent`: Boolean true only when zero specs exist or all specs lack valid/parsed operations (`total_doc_ops == 0 and unparsed_cnt == len(specs)`).

## 2. Staleness & Duplication Detection

- `stale_spec_candidates`: Specifications containing operations yet achieving zero observed overlap when Stage 34 endpoints exist for the target.
- `duplicate_spec_hashes`: Specifications sharing identical post-redaction `content_sha256` across distinct canonical URLs or file locations.
