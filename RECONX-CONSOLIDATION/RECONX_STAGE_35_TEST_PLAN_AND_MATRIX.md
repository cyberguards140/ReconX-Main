# ReconX Stage 35 — Test Plan & Coverage Matrix

## 1. Test Files Authored

1. `tests/unit/test_stage35_api_schema.py` (10 comprehensive multi-assertion tests)
2. `tests/unit/test_stage35_security_and_scale.py` (6 adversarial security & scale tests)

## 2. Verification Domain Coverage Matrix

| Domain / Section | Test Case | Assertions Covered |
|---|---|---|
| Format Detection & Exact Versions (Sec. 3) | `test_supported_formats_and_exact_version_preservation` | OpenAPI 3.0.3 YAML, 3.1.0 JSON (webhooks + nullable arrays), 3.2.0 (`QUERY`), Swagger 2.0 (`host`/`basePath`/`definitions`), unsupported OAS 4.5.0 (`UNSUPPORTED_VERSION`), AsyncAPI 2.6.0, GraphQL SDL, Postman Collection (`UNSUPPORTED_FORMAT`) |
| JSON Schema & Bounded `$ref` (Sec. 3.3, 4) | `test_json_schema_draft_detection_and_internal_ref_resolution` | Draft 7 & Draft 2020-12 (`$defs`/`definitions`), resolved `#/$defs/*`, circular reference guard (`CIRCULAR`), unresolved missing pointer (`UNRESOLVED_MISSING`), external HTTP `$ref` preserved without auto-fetch (`UNRESOLVED_EXTERNAL_BLOCKED`) |
| Structural Validation (Sec. 5) | `test_validation_catches_duplicates_missing_fields_and_partial_specs` | `PARTIALLY_PARSED`, `MISSING_INFO_VERSION`, `INVALID_PATH_LEADING_SLASH`, `DUPLICATE_OPERATION_ID`, `UNDECLARED_PATH_PARAMETER`, `PATH_PARAM_NOT_REQUIRED`, `UNDEFINED_SECURITY_SCHEME` |
| Correlation & Graph Projection (Sec. 9–10) | `test_cross_stage_correlation_ambiguity_coverage_and_graph` | Stage 34 endpoint matching, server basePath normalization, `AMBIGUOUS_MATCH` non-merging across `/v1/ambig` vs `/v2/ambig`, `DOCUMENTED_ONLY`, `UNDOCUMENTED_ENDPOINT`, `auth_discrepancy`, `parameter_discrepancies`, Stage 33 asset linking, `topology_service.get_raw_elements` |
| Snapshots, Diffing & SQLite Repo (Sec. 11–12) | `test_historical_snapshot_and_semantic_diff` | Immutable SHA-256 snapshots, breaking candidates (removed operation, optional->required, type change), added operation, deprecation, SQLite row counts across `api_schema_sessions` & `api_schema_changes` |
| Parameter Registry & Tri-State Booleans (Sec. 13) | `test_tristate_booleans_and_parameter_registry_parity` | 23 legacy CLI binary tools intact, `api_schema` (`34` params, `21` booleans), `INHERITED_DEFAULT` vs `EXPLICITLY_OFF` vs `EXPLICITLY_ON` |
| Passive-First & Authorized HTTP (Sec. 6–7) | `test_passive_by_default_and_controlled_http_retrieval` | Zero HTTP calls under `passive_local` (`SKIPPED_PASSIVE`), authorized fetch (`FETCHED`) under `authorized_url_fetch`, `cancel_session` |
| CLI Parity (Sec. 14) | `test_cli_api_schema_commands_and_exports` | `profiles`, `import-file --json-out`, `show`, `operations --method GET`, `components`, `security-schemes`, `refs`, `export` (`json|markdown|html|csv`) |
| Authenticated REST API (Sec. 15) | `test_fastapi_api_schema_routes_auth_and_flows` | `401` on unauthenticated GET, `get_current_user` / `require_operator` flows, `profiles`, `import`, `sessions/{id}`, `operations`, `components`, `security-schemes`, `references`, `coverage`, `export?fmt=html` (`X-Content-Type-Options: nosniff`) |
| Dashboard V2 Parity (Sec. 16) | `test_dashboard_v2_stage35_wiring_and_layout_invariance` | 7 TopNav tabs intact, 10 Right Cockpit tabs intact, `"api_schema"` in `TOOL_PARAMETER_CATALOG`, `#stage35SchemaSection`, `runStage35Discover`, `importStage35Inline` |
| Anti-SSRF & DNS Rebinding (Sec. 17) | `test_ssrf_and_dns_rebinding_blocks`, `test_redirect_to_internal_ssrf_blocked` | `127.0.0.1`, `localhost`, `169.254.169.254`, `10/8`, `192.168/16`, `file://`, `ftp://`, `user:pass@`, DNS resolution to loopback/metadata, lab mode still blocking metadata, 302 redirect hop to `169.254.169.254` |
| YAML/JSON DoS & Path Containment (Sec. 17) | `test_malicious_yaml_bombs_custom_tags_and_depth_bounds`, `test_path_traversal_and_oversized_import_blocked` | Billion-laughs anchor/alias bomb, `!!python/object/apply`, nesting depth > 16, `../` traversal, symlink escape, oversized local file |
| Secret Redaction & HTML XSS (Sec. 17) | `test_secret_redaction_and_html_xss_escaping` | Userinfo, `sk_live_...`, `Bearer eyJ...`, `AKIA...` scrubbed; `<script>` & `<img onerror>` HTML-escaped |
| Performance & Memory Scale (Sec. 18) | `test_performance_scale_benchmark` | 10-op, 150-op, 600-op OpenAPI 3.0.3 ingestion within bounded time and memory |
