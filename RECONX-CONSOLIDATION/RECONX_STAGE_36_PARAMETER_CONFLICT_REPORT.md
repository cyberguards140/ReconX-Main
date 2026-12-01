# ReconX Stage 36 — Parameter Conflict & Discrepancy Report

## 1. Conflict Taxonomy (`ParameterConflictKind`)

When `enable_type_conflict_detection=True` and cross-source evidence disagrees within `(host, endpoint_path, key_name)`, `ParameterCorrelator` surfaces descriptive `ParameterConflictRecord` rows (persisted in `api_param_conflicts`):

| `ParameterConflictKind` | Trigger Condition | Non-Claim Discipline |
|---|---|---|
| `location_conflict` | Sources disagree on parameter location (e.g. OpenAPI `query` vs JS `REQUEST_BODY`, verified on `limit` in integration test) | Reports source discrepancy cleanly without asserting exploitability |
| `type_conflict` | Incompatible `structural_type` declarations (`string` vs `integer`) | Records conflicting types `detail_a` vs `detail_b` |
| `requiredness_conflict` | `explicitly_required` vs `explicitly_optional` across sources | Highlights contract skew between client & docs |
| `documented_unobserved` | Present in OpenAPI/Swagger (`stage35`) but absent from JS/crawl/HTTP traffic | Identifies unused or cold documented surface |
| `observed_undocumented` | Present in URL/HTTP observations (`location != HEADER`) but absent from discovered specs | Surfaces undocumented observed API inputs cleanly |
| `js_absent_from_spec` | Referenced in collected JS/GraphQL code without spec entry | Flags client-side drift relative to docs |
| `url_absent_from_js` | Observed in crawled/URL evidence without JS reference | Captures server/link-driven query inputs |
| `historical_only` | Present exclusively in Stage 27 archive URLs (`HISTORICAL_ONLY`) | Preserves legacy parameter history without asserting live server removal |
