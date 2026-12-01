# STAGE 43 — Cross-Source Duplicate Intelligence Report

## Real Multi-Stage & Cross-Source Consolidation Verified

| Cross-Source Scenario | Input Pair | Stage 43 Result |
|---|---|---|
| Subdomain enumeration (`subfinder` vs `amass`) | `"API.TARGET.COM."` & `"api.target.com"` | Same canonical ID; `distinct_source_count=2`, `agreement_state=multi_source_corroborated`, both raw values & evidence retained |
| Host & Network (`hostname` vs `network_service`) | `sub1.demo.org` (`subfinder`) vs `sub1.demo.org:443/tcp` (`naabu`) | Separate entity types preserved cleanly (host entity vs port/protocol service instance) |
| Web / API (`api_intel` vs `openapi`) | `GET .../v1/users/:id` vs `GET .../v1/users/{id}` | Consolidated cleanly while separating `POST .../v1/users/{id}` |
| External Providers (`shodan` vs `censys`) | `"1.2.3.4"` with distinct `provider_id` | Separated by `(provider_id, query_type, source_record_id)` so provider attribution & confidences stay independent |
| Real DB Audit (`665` records across Stages 7–42) | Existing ReconX multi-stage rows | Consolidated `665` observations -> **`537`** canonical entities (`126` duplicate associations resolved cleanly, `516` candidates queued for operator review, `2` failed normalizations isolated) |
