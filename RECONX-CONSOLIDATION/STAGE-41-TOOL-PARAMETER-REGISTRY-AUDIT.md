# STAGE 41 — Universal Tool Parameter Registry Audit (`tech_lifecycle`)

**Audit Date:** 2026-11-29  
**Source Modules:** [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/catalogue.py), [registry.py](file:///data/home/Downloads/ReconX/src/reconx/core/parameters/registry.py)

---

## 1. Registry Registration & Totals

- **Subsystem Tool ID:** `"tech_lifecycle"` (version `"4.1.0"`)
- **Registered In:** `parameter_registry._ensure_subsystem_schemas()` -> `parameter_registry.list_subsystem_schemas()` (alongside `api_parameters`, `api_schema`, `app_communication`, `external_intel`, `infra_intel`, `tech_intel`)
- **Total Parameters:** **52**
  - **Boolean Controls:** **38**
  - **Non-Boolean Controls:** **14** (`enum`, `string`, `integer`, `decimal`)
- **Parameter Group Distribution (`7` Groups):**
  - `general`: **4**
  - `discovery`: **5**
  - `filter`: **8**
  - `probe`: **9**
  - `timing`: **8**
  - `output`: **7**
  - `advanced`: **11**
- **Mandatory Stage 41 Safeguards (`5`):** `never_infer_vulnerability_from_lifecycle`, `never_fabricate_version_parts`, `never_infer_eol_from_missing_releases`, `redact_credentials_and_secrets`, `validate_source_urls_ssrf`.

## 2. Complete 52-Parameter Schema Inventory

| # | Parameter ID | Group | Type | Default | CLI Flag | Display Name |
|---|---|---|---|---|---|---|
| 1 | `profile` | `general` | `enum` | `passive_local_only` | `--profile` | Execution Profile |
| 2 | `as_of_date` | `general` | `string` | `None` | `--as-of-date` | Evaluation Date Override (YYYY-MM-DD) |
| 3 | `selected_categories` | `filter` | `string` | `None` | `--categories` | Categories Filter |
| 4 | `selected_external_sources` | `discovery` | `string` | `None` | `--sources` | External Lifecycle Sources |
| 5 | `refresh_mode` | `general` | `enum` | `cache_first` | `--refresh-mode` | Refresh Policy |
| 6 | `eol_uncertainty_policy` | `filter` | `enum` | `conservative_unknown` | `--uncertainty-policy` | EOL Uncertainty Policy |
| 7 | `enable_tech_lifecycle` | `general` | `boolean` | `True` | `--tech-lifecycle` | Enable Stage 41 Lifecycle Intelligence |
| 8 | `ingest_stage38_detections` | `discovery` | `boolean` | `True` | `--ingest-s38` | Ingest Stage 38 Detections |
| 9 | `ingest_stage39_infrastructure` | `discovery` | `boolean` | `True` | `--ingest-s39` | Ingest Stage 39 Infrastructure Context |
| 10 | `ingest_stage37_app_comm` | `discovery` | `boolean` | `True` | `--ingest-s37` | Ingest Stage 37 Frontend/Backend Map |
| 11 | `ingest_stage20_versions` | `discovery` | `boolean` | `True` | `--ingest-s20` | Ingest Stage 20 Service Versions |
| 12 | `include_web_servers` | `filter` | `boolean` | `True` | `--inc-web-servers` | Include Web Servers & Proxies |
| 13 | `include_frameworks_runtimes` | `filter` | `boolean` | `True` | `--inc-frameworks` | Include Frameworks & Runtimes |
| 14 | `include_cms_databases` | `filter` | `boolean` | `True` | `--inc-cms-db` | Include CMS & Databases |
| 15 | `include_edge_cloud` | `filter` | `boolean` | `True` | `--inc-edge-cloud` | Include CDN & Cloud Infrastructure |
| 16 | `include_other_technologies` | `filter` | `boolean` | `True` | `--inc-other` | Include Build/Auth/Other Tools |
| 17 | `enable_version_normalization` | `probe` | `boolean` | `True` | `--normalize-versions` | Normalize Versions |
| 18 | `strict_non_fabrication` | `probe` | `boolean` | `True` | `--strict-non-fab` | Strict Non-Fabrication Mode |
| 19 | `enable_release_history_matching` | `probe` | `boolean` | `True` | `--match-releases` | Match Release History |
| 20 | `enable_eol_evaluation` | `probe` | `boolean` | `True` | `--evaluate-eol` | Evaluate Lifecycle & EOL Status |
| 21 | `enable_version_comparison` | `probe` | `boolean` | `True` | `--compare-versions` | Compare Against Newer Releases |
| 22 | `preserve_unknowns` | `probe` | `boolean` | `True` | `--preserve-unknowns` | Preserve Unknowns Explicitly |
| 23 | `preserve_conflicts` | `probe` | `boolean` | `True` | `--preserve-conflicts` | Preserve Conflicting Observations |
| 24 | `enable_historical_comparison` | `probe` | `boolean` | `True` | `--history` | Enable Historical Comparison |
| 25 | `enable_graph_integration` | `probe` | `boolean` | `True` | `--graph` | Project Stage 22 Graph Nodes |
| 26 | `enable_external_lifecycle_lookup` | `advanced` | `boolean` | `False` | `--ext-lookup` | Enable External Lifecycle Lookup (Opt-In) |
| 27 | `confirm_external_tech_disclosure` | `advanced` | `boolean` | `False` | `--confirm-ext` | Confirm External Technology Query |
| 28 | `reuse_stage40_provider_vault` | `advanced` | `boolean` | `True` | `--reuse-s40` | Reuse Stage 40 Vault & Quotas |
| 29 | `allow_stale_lifecycle_data` | `advanced` | `boolean` | `True` | `--allow-stale` | Allow Stale Cached Data |
| 30 | `force_refresh` | `advanced` | `boolean` | `False` | `--force-refresh` | Force Refresh Feeds |
| 31 | `respect_source_freshness_ttl` | `advanced` | `boolean` | `True` | `--respect-ttl` | Enforce Freshness TTL Checks |
| 32 | `enable_cancellation` | `timing` | `boolean` | `True` | `--allow-cancel` | Allow Graceful Cancellation |
| 33 | `never_infer_vulnerability_from_lifecycle` | `advanced` | `boolean` | `True` | `--guard-no-vuln` | Never Infer CVEs/Vulnerabilities from EOL |
| 34 | `never_fabricate_version_parts` | `advanced` | `boolean` | `True` | `--guard-no-fab` | Never Fabricate Missing Version Parts |
| 35 | `never_infer_eol_from_missing_releases` | `advanced` | `boolean` | `True` | `--guard-no-guess-eol` | Never Infer EOL Without Evidence |
| 36 | `redact_credentials_and_secrets` | `advanced` | `boolean` | `True` | `--guard-redact` | Redact Credentials & Secrets |
| 37 | `validate_source_urls_ssrf` | `advanced` | `boolean` | `True` | `--guard-ssrf` | Enforce SSRF URL Allowlist |
| 38 | `output_json` | `output` | `boolean` | `True` | `--out-json` | Include JSON Output Support |
| 39 | `output_markdown` | `output` | `boolean` | `True` | `--out-md` | Include Markdown Output Support |
| 40 | `output_html` | `output` | `boolean` | `True` | `--out-html` | Include HTML Output Support |
| 41 | `include_provenance` | `output` | `boolean` | `True` | `--include-provenance` | Include Source Provenance |
| 42 | `include_conflicts` | `output` | `boolean` | `True` | `--include-conflicts` | Include Conflicts |
| 43 | `include_unknowns` | `output` | `boolean` | `True` | `--include-unknowns` | Include Unknowns & Uncertainty Notes |
| 44 | `include_timeline` | `output` | `boolean` | `True` | `--include-timeline` | Include Lifecycle Timeline Dates |
| 45 | `min_confidence_threshold` | `filter` | `decimal` | `0.0` | `--min-conf` | Minimum Detection Confidence |
| 46 | `upcoming_eol_window_days` | `timing` | `integer` | `180` | `--eol-window-days` | Upcoming EOL Window (days) |
| 47 | `freshness_policy_ttl_seconds` | `timing` | `integer` | `86400` | `--policy-ttl` | Policy Freshness TTL (sec) |
| 48 | `freshness_release_ttl_seconds` | `timing` | `integer` | `21600` | `--release-ttl` | Release Feed Freshness TTL (sec) |
| 49 | `freshness_local_ttl_seconds` | `timing` | `integer` | `604800` | `--local-ttl` | Local Catalogue TTL (sec) |
| 50 | `max_technologies` | `timing` | `integer` | `500` | `--max-tech` | Max Technologies Evaluated |
| 51 | `request_timeout_seconds` | `timing` | `decimal` | `10.0` | `--timeout` | External Request Timeout (sec) |
| 52 | `max_concurrency` | `timing` | `integer` | `4` | `--concurrency` | Max Concurrent Source Requests |

Verified by `test_stage41_complete_52_parameter_parity_booleans_and_guards` and `test_stage5_parameters.py`.
