# ReconX Stage 38 — Complete Parameter Catalogue (`tech_intel`)

**Schema Version:** `3.8.0`  
**Total Parameters:** **`63`** (`41` boolean toggles, `22` non-boolean parameters; **`63` supported**, `0` unsupported)  
**Groups (`6`):** `advanced`, `discovery`, `filter`, `general`, `output`, `timing`

---

## 1. General & Profile Settings (`1` Enum + `2` Path/Dir + `2` Booleans)
- `tech_intel.profile` (`--profile`/`-p`, ENUM, default `passive_standard`)
- `tech_intel.allow_cancellation` (`--allow-cancel/--no-allow-cancel`, BOOL, default `True`)
- `tech_intel.rule_catalogue_path` (`--catalogue-path`, FILE, default `None`)
- `tech_intel.user_rule_directory` (`--user-rules-dir`, DIRECTORY, default `None`)
- `tech_intel.allow_user_rules` (`--user-rules/--no-user-rules`, BOOL, default `True`)

## 2. Discovery & Category Toggles (`21` Booleans in `discovery`, `output` & `filter`)
`enable_tech_fingerprinting` (`--tech-fp`), `enable_web_server_detection` (`--detect-servers`), `enable_frontend_framework_detection` (`--detect-frontend`), `enable_js_library_detection` (`--detect-js-libs`), `enable_css_framework_detection` (`--detect-css`), `enable_backend_framework_detection` (`--detect-backend`), `enable_cms_detection` (`--detect-cms`), `enable_build_tool_detection` (`--detect-bundlers`), `enable_api_tech_detection` (`--detect-api-tech`), `enable_auth_tech_detection` (`--detect-auth`), `enable_database_signal_detection` (`--detect-databases`), `enable_cdn_hosting_correlation` (`--detect-cdn`), `enable_analytics_integration_detection` (`--detect-analytics`), `enable_language_runtime_detection` (`--detect-languages`), `enable_version_extraction` (`--extract-versions`), `enable_evidence_correlation` (`--correlate-evidence`), `enable_third_party_classification` (`--classify-third-party`), `enable_page_level_detection` (`--page-scope`), `enable_asset_level_detection` (`--asset-scope`), `enable_external_adapter_ingestion` (`--ingest-adapters`), `enable_unknown_retention` (`--retain-unknown`).

## 3. Matching, Normalization, Validation & Resource Limits
- `min_confidence_threshold` (`--min-confidence`, DECIMAL `0.0–1.0`, default `0.25`)
- `header_evidence_weight` (`--weight-header`, `0.85`), `body_evidence_weight` (`--weight-body`, `0.90`), `asset_evidence_weight` (`--weight-asset`, `0.92`)
- `duplicate_evidence_policy` (`--dup-evidence`), `conflicting_evidence_policy` (`--conflict-policy`), `version_matching_policy` (`--version-policy`)
- `enable_alias_normalization` (`--normalize-aliases`), `enable_false_positive_filtering` (`--apply-fp`)
- `rule_validation_mode` (`--rule-validation`), `imported_rule_policy` (`--import-policy`)
- `max_rules_per_run` (`--max-rules`, `2000`), `max_evidence_per_tech` (`--max-evidence-tech`, `200`), `max_assets_processed` (`--max-assets`, `2000`), `max_response_metadata_bytes` (`--max-body-bytes`, `524288`), `max_source_excerpt_length` (`--max-excerpt-len`, `240`), `processing_timeout_seconds` (`--timeout`, `30.0`), `max_concurrency` (`--concurrency`, `4`), `max_graph_nodes` (`--max-graph-nodes`, `400`), `max_graph_edges` (`--max-graph-edges`, `1000`), `max_traversal_depth` (`--max-depth`, `4`)

## 4. Mandatory Non-Overridable Privacy Safeguards (`4` Booleans)
- `redact_sensitive_headers` (`--redact-headers`), `redact_cookie_values` (`--redact-cookies`), `redact_secrets` (`--redact-secrets`), `redact_exports` (`--redact-exports`) — forcibly enforced ON regardless of profile or CLI `--no-*` override.

## 5. Output & Graph Booleans (`12` Booleans)
`enable_historical_comparison` (`--history`), `enable_graph_integration` (`--graph`), `output_json` (`--out-json`), `output_markdown` (`--out-md`), `output_html` (`--out-html`), `output_csv` (`--out-csv`), `include_evidence` (`--include-evidence`), `include_confidence` (`--include-confidence`), `include_version_candidates` (`--include-versions`), `include_historical_changes` (`--include-history`), `include_false_positives` (`--include-fps`), `include_provenance` (`--include-provenance`).
