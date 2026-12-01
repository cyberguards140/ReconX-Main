# ReconX Stage 36 — Test Evidence Report

## 1. Stage 36 Dedicated Unit, Integration, Security & Scale Tests

Files created:
- `tests/unit/test_stage36_api_parameters.py` (`6` comprehensive tests)
- `tests/unit/test_stage36_security_and_scale.py` (`4` adversarial security & scale benchmark tests)

| # | Test Case | Verified Scope | Outcome |
|---:|---|---|---|
| 1 | `test_query_string_ordering_duplicates_empty_separators_and_notation` | Query position ordering, `&` vs `;` separators, empty (`k=`) vs flag (`flag`), duplicate key preservation, `items[]`, `filter[status]`, `dot.field`, conservative `UNKNOWN` requiredness | PASSED |
| 2 | `test_query_decoding_unicode_and_case_policies` | `CASE_INSENSITIVE_KEY` vs `CASE_SENSITIVE` (retaining original casing), `RAW_PRESERVE` vs `safe_utf8`, `NFC` vs `NFKC` Unicode ligatures (`ﬁlter`), `DEDUP_IDENTICAL` occurrence grouping | PASSED |
| 3 | `test_nested_body_openapi_json_and_xml_extraction` | OpenAPI `allOf`/`$ref`/`additionalProperties`, `user.email` (`REQUIRED_BY_INHERITANCE`), `user` & `user_id` (`EXPLICITLY_REQUIRED`), `items[].sku`, safe `defusedxml` XML elements & `@attr` extraction | PASSED |
| 4 | `test_static_js_graphql_headers_cookies_and_cross_stage_correlation` | Cross-stage ingestion across Stage 35 + Stage 34 + Stage 33 + Stage 24 HTTP headers/cookies + JS `URLSearchParams`/template literals + GraphQL variables/args, `LOCATION_CONFLICT`, `SharedParameterGroup`, redacted cookie flags, SQLite FK persistence (13 tables), Stage 22 graph projection | PASSED |
| 5 | `test_cross_application_isolation_and_historical_diff` | Separate-host isolation (`app1.example.com` vs `app2.example.com`), snapshot diff (`RENAMED_CANDIDATE` vs `NO_LONGER_OBSERVED` when rename detection disabled) | PASSED |
| 6 | `test_registry_tristate_booleans_cli_api_and_dashboard_v2` | `parameter_registry` (`42` total, `31` bool, `11` non-bool, `5` profiles), tri-state flags, CLI `api-parameters` commands, FastAPI `401` auth check + authenticated CRUD/`nosniff` CSV export + cancel, Dashboard V2 tabs/`TOOL_PARAMETER_CATALOG`/`#stage36ParamSection`/redaction guard | PASSED |
| 7 | `test_mandatory_redaction_cannot_be_overridden_and_blocks_all_secrets` | Attempting to disable all 5 `MANDATORY_REDACTION_FLAGS` emits 5 warnings, keeps flags `True`, and blocks JWT/AWS/Stripe/basic-auth/password leaks across JSON, Markdown, HTML & CSV | PASSED |
| 8 | `test_xss_html_escaping_csv_injection_and_path_traversal_guards` | `<script>`/`onerror=` HTML-escaped, `=`/`+`/`@` CSV formula injection prefixed `'`, path traversal `../` rejected with `PermissionError` | PASSED |
| 9 | `test_bounded_dos_circular_ref_xxe_and_malformed_inputs` | XXE blocked by `defusedxml`, circular `$ref` bounded, deep JSON capped by `max_structural_path_depth`, 1000-char names clamped & control chars stripped | PASSED |
| 10 | `test_stage36_performance_and_memory_benchmarks` | Small (`0.0866s`/`1.09 MiB`), Medium (`0.5979s`/`12.70 MiB`), Large (`3.3166s`/`62.35 MiB`) end-to-end scale benchmarks | PASSED |
