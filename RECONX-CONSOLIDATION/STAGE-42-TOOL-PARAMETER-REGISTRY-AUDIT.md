# STAGE 42 — Tool Parameter Registry Audit (`tool_health`, 52 Parameters)

**Registry:** [parameters/registry.py](file:///data/home/Downloads/ReconX/src/reconx/core/parameters/registry.py) (`_ensure_subsystem_schemas()`)  
**Counts Verified via `parameter_registry.get_schema("tool_health")`:** **`52`** total = **`38`** booleans (`toggle`) + **`14`** non-booleans across **`7`** groups (`general`, `filter`, `discovery`, `probe`, `timing`, `output`, `advanced`).

---

## Complete 52-Parameter Catalog

| # | Name | Type | Control | Group | Default | CLI Flag |
|---:|---|---|---|---|---|---|
| 1 | `profile` | `enum` | `dropdown` | `general` | `quick_local_health` | `--profile` |
| 2 | `selected_tool_ids` | `string` | `text` | `filter` | `None` | `--tools` |
| 3 | `selected_categories` | `string` | `text` | `filter` | `None` | `--categories` |
| 4 | `platform_filter` | `enum` | `dropdown` | `filter` | `None` | `--platform` |
| 5 | `release_channel_filter` | `enum` | `dropdown` | `filter` | `stable` | `--channel` |
| 6 | `dependency_policy` | `enum` | `dropdown` | `filter` | `warn_optional_block_required` | `--dep-policy` |
| 7 | `path_resolution_policy` | `enum` | `dropdown` | `discovery` | `configured_then_go_then_path` | `--path-policy` |
| 8 | `custom_discovery_paths` | `string` | `text` | `discovery` | `None` | `--search-paths` |
| 9 | `enable_tool_health` | `boolean` | `toggle` | `general` | `True` | `--tool-health` |
| 10 | `include_binary_tools` | `boolean` | `toggle` | `filter` | `True` | `--inc-binaries` |
| 11 | `include_network_utilities` | `boolean` | `toggle` | `filter` | `True` | `--inc-network` |
| 12 | `include_supporting_utilities` | `boolean` | `toggle` | `filter` | `True` | `--inc-support` |
| 13 | `include_external_providers` | `boolean` | `toggle` | `filter` | `True` | `--inc-providers` |
| 14 | `include_retired_tools` | `boolean` | `toggle` | `filter` | `True` | `--inc-retired` |
| 15 | `enable_multi_version_discovery` | `boolean` | `toggle` | `discovery` | `True` | `--multi-discovery` |
| 16 | `prefer_custom_then_path` | `boolean` | `toggle` | `discovery` | `True` | `--prefer-custom` |
| 17 | `require_executable_identity` | `boolean` | `toggle` | `probe` | `True` | `--verify-identity` |
| 18 | `allow_ambiguous_executable` | `boolean` | `toggle` | `discovery` | `False` | `--allow-ambiguous` |
| 19 | `enable_version_detection` | `boolean` | `toggle` | `probe` | `True` | `--detect-versions` |
| 20 | `enable_functional_checks` | `boolean` | `toggle` | `probe` | `True` | `--func-checks` |
| 21 | `enable_adapter_compatibility` | `boolean` | `toggle` | `probe` | `True` | `--compat-check` |
| 22 | `enable_parameter_version_checks` | `boolean` | `toggle` | `probe` | `True` | `--param-compat` |
| 23 | `enable_capability_matrix` | `boolean` | `toggle` | `probe` | `True` | `--cap-matrix` |
| 24 | `enable_dependency_audit` | `boolean` | `toggle` | `probe` | `True` | `--dep-audit` |
| 25 | `enable_provider_health_check` | `boolean` | `toggle` | `probe` | `True` | `--provider-health` |
| 26 | `probe_external_provider_live` | `boolean` | `toggle` | `advanced` | `False` | `--probe-live-providers` |
| 27 | `enable_update_intelligence` | `boolean` | `toggle` | `advanced` | `False` | `--check-updates` |
| 28 | `confirm_external_release_lookup` | `boolean` | `toggle` | `advanced` | `False` | `--confirm-release-lookup` |
| 29 | `enable_advisory_collection` | `boolean` | `toggle` | `probe` | `True` | `--advisories` |
| 30 | `enable_lifecycle_context` | `boolean` | `toggle` | `probe` | `True` | `--lifecycle-context` |
| 31 | `enable_history_tracking` | `boolean` | `toggle` | `probe` | `True` | `--history` |
| 32 | `preserve_temporary_failures` | `boolean` | `toggle` | `advanced` | `True` | `--preserve-temp` |
| 33 | `strict_compatibility_gate` | `boolean` | `toggle` | `advanced` | `False` | `--strict-compat` |
| 34 | `block_incompatible_execution` | `boolean` | `toggle` | `advanced` | `True` | `--block-incompat` |
| 35 | `respect_check_cache` | `boolean` | `toggle` | `timing` | `True` | `--use-cache` |
| 36 | `enable_cancellation` | `boolean` | `toggle` | `timing` | `True` | `--allow-cancel` |
| 37 | `forbid_auto_update_or_install` | `boolean` | `toggle` | `advanced` | `True` *(LOCKED)* | `--guard-no-autoupdate` |
| 38 | `forbid_arbitrary_command_exec` | `boolean` | `toggle` | `advanced` | `True` *(LOCKED)* | `--guard-no-exec` |
| 39 | `validate_executable_paths` | `boolean` | `toggle` | `advanced` | `True` *(LOCKED)* | `--guard-path-check` |
| 40 | `redact_credentials_and_env` | `boolean` | `toggle` | `advanced` | `True` *(LOCKED)* | `--guard-redact` |
| 41 | `validate_provider_urls_ssrf` | `boolean` | `toggle` | `advanced` | `True` *(LOCKED)* | `--guard-ssrf` |
| 42 | `output_json` | `boolean` | `toggle` | `output` | `True` | `--out-json` |
| 43 | `output_markdown` | `boolean` | `toggle` | `output` | `True` | `--out-md` |
| 44 | `output_html` | `boolean` | `toggle` | `output` | `True` | `--out-html` |
| 45 | `include_remediation` | `boolean` | `toggle` | `output` | `True` | `--include-remediation` |
| 46 | `include_evidence` | `boolean` | `toggle` | `output` | `True` | `--include-evidence` |
| 47 | `check_timeout_seconds` | `decimal` | `number` | `timing` | `3.0` | `--timeout` |
| 48 | `check_interval_seconds` | `integer` | `number` | `timing` | `3600` | `--interval` |
| 49 | `cache_retention_seconds` | `integer` | `number` | `timing` | `3600` | `--cache-ttl` |
| 50 | `max_concurrency` | `integer` | `number` | `timing` | `4` | `--concurrency` |
| 51 | `retry_count` | `integer` | `number` | `timing` | `1` | `--retries` |
| 52 | `max_output_bytes` | `integer` | `number` | `timing` | `16384` | `--max-bytes` |
