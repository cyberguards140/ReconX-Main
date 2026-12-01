# ReconX Stage 40 — Complete Parameter Catalogue (`external_intel`)

**Source:** [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/catalogue.py) (`get_stage40_parameter_schema()`)  
**Registry Registration:** `"external_intel"` in [registry.py](file:///data/home/Downloads/ReconX/src/reconx/core/parameters/registry.py)

---

## 1. Authoritative Schema Totals
- **Tool ID:** `external_intel` (v4.0.0)
- **Total Parameters:** **`75`** (`75` supported, `0` unsupported)
- **Boolean Toggles:** **`53`**
- **Non-Boolean Settings:** **`22`** (`string`, `enum`, `integer`, `decimal`)
- **Parameter Groups (7):** `advanced`, `discovery`, `filter`, `general`, `output`, `probe`, `timing`
- **Mandatory Guards (`6` enforced ON):** `block_credential_leakage`, `redact_exports`, `redact_logs_and_errors`, `validate_provider_endpoints_ssrf`, `no_cost_retries_only`, `respect_provider_retention_limits`.

## 2. Complete Parameter Inventory by Group

### Group: `general` & `discovery` (Provider & Category Controls)
- Non-booleans: `profile` (`--profile`), `selected_providers` (`--providers`), `selected_categories` (`--categories`), `query_type` (`--query-type`), `api_version_override` (`--api-version`), `region_override` (`--region`).
- Booleans: `enable_external_intelligence` (`--ext-intel`, default `True`), `enable_domain_providers` (`True`), `enable_dns_providers` (`True`), `enable_ip_asn_providers` (`True`), `enable_ct_providers` (`True`), `enable_asset_providers` (`True`), `enable_url_history_providers` (`True`), `enable_reputation_providers` (`False` conservative default!), `enable_tech_infra_providers` (`True`), `reuse_existing_adapters` (`True`).

### Group: `probe` (Planning, Execution, Correlation & History)
- Booleans: `enable_query_deduplication` (`True`), `enable_query_batching` (`True`), `enable_pagination` (`True`), `dry_run` (`False`), `enable_response_normalization` (`True`), `enable_correlation` (`True`), `enable_conflict_detection` (`True`), `enable_historical_comparison` (`True`), `enable_graph_integration` (`True`), `allow_cancellation` (`True`).

### Group: `filter` & `advanced` (Privacy, Scope, Security & Cache Retention)
- Non-booleans: `sensitive_domain_patterns` (`--exclude-sensitive`), `stale_result_policy` (`--stale-policy`: `flag_and_retain`, `skip_stale`, `purge_stale`), `cache_duration_seconds` (`3600`), `max_results_per_provider` (`100`), `page_size` (`50`), `max_pages` (`3`), `max_response_bytes` (`2097152`).
- Booleans (Scope/Disclosure): `enable_external_disclosure` (`True`), `enable_public_submissions` (`False`), `public_submission_confirmed` (`False`), `enable_reputation_queries` (`True`), `exclude_sensitive_domains` (`True`), `exclude_private_assets` (`True`), `exclude_internal_ips` (`True`), `exclude_authenticated_urls` (`True`).
- Booleans (Mandatory Guards): `block_credential_leakage` (`True`), `redact_exports` (`True`), `redact_logs_and_errors` (`True`), `validate_provider_endpoints_ssrf` (`True`), `no_cost_retries_only` (`True`), `respect_provider_retention_limits` (`True`).
- Booleans (Cache/Retention): `enable_cache` (`True`), `force_refresh` (`False`), `retain_stale_on_failure` (`True`), `store_raw_response_where_permitted` (`True`), `retain_normalized_evidence` (`True`).

### Group: `timing` (Rate Limits, Budgets & Reliability)
- Non-booleans: `request_timeout_seconds` (`10.0`), `max_retries` (`2`), `backoff_base_seconds` (`0.5`), `max_concurrency` (`4`), `provider_request_budget` (`25`), `per_run_request_budget` (`50`), `per_query_budget` (`15`), `quota_warning_threshold_pct` (`80`), `cooldown_seconds` (`60`).
- Booleans: `enable_retries` (`True`), `enable_circuit_breaker` (`True`), `respect_provider_rate_limits` (`True`).

### Group: `output` (Exports & Attribution)
- Booleans: `output_json` (`True`), `output_markdown` (`True`), `output_html` (`True`), `output_csv` (`True`), `include_provider_metadata` (`True`), `include_provenance` (`True`), `include_confidence` (`True`), `include_quota_usage` (`True`), `include_errors` (`True`), `include_cache_status` (`True`), `include_conflicts` (`True`).
