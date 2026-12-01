# ReconX Stage 35 — Passive Discovery & Opt-In Candidate Probing Report

## 1. Passive-First Design Doctrine

Default profiles (`passive_local`, `evidence_correlate`) keep `enable_retrieval=False` and `enable_candidate_probing=False`. Stage 35 makes **zero network connections** by default, harvesting existing evidence pointers cleanly from upstream ReconX services.

## 2. Cross-Stage Evidence Sources (`gather_cross_stage_intelligence`)

1. **Stage 34 (`api_intel_service._sessions`)**: Ingests endpoints categorized as `ApiEndpointCategory.DOCS_SPEC` or matching schema path indicators (`openapi`, `swagger`, `api-docs`, `apidocs`, `schema.json/yaml`).
2. **Stage 33 (`js_endpoint_service._sessions`)**: Extracts `EndpointCategory.DOCUMENTATION_SCHEMA` hits and frontend script/referring-page provenance links.
3. **Stage 25 (`crawl_service._sessions`)**: Collects crawled resources matching documentation/schema patterns.
4. **Stage 30 (`application_structure_service._snapshots`)**: Harvests `ComponentCategory.DOCUMENTATION` pages and `ApplicationApiReference` pointers.
5. **Stage 27 (`archive_service._sessions`)**: Harvests historical `HistoricalResourceCategory.DOCUMENTATION` URLs.

When `enable_retrieval=False`, discovered URLs are recorded with `RetrievalStatus.SKIPPED_PASSIVE` rather than fetched.

## 3. Bounded Opt-In Candidate Path Discovery

Only when BOTH `enable_retrieval=True` AND `enable_candidate_probing=True` (`authorized_candidate_discovery` / `lab_isolated` profiles or explicit CLI/API overrides), `SafeSpecRetriever.probe_candidates` checks up to `max_candidate_paths` (default `25`, cap `200`) well-known schema paths (`STAGE35_CANDIDATE_PATHS`) via GET-only requests bounded by `max_concurrency` and `request_timeout_seconds`, aborting cleanly if `cancel_session` is triggered.
