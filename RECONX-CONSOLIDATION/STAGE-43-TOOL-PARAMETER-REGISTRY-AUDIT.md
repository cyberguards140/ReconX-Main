# STAGE 43 — Tool Parameter Registry Audit (`deduplication`, 52 Parameters)

**Schema Verification:** `parameter_registry.get_schema("deduplication")` -> **`52` total** = **`38` boolean toggles** + **`14` non-booleans** across **`7` groups** (`general`, `filter`, `discovery`, `probe`, `timing`, `output`, `advanced`), preserving `len(parameter_registry.list_schemas()) == 23`.

| # | Name | Type | Control | Group | Default | CLI Flag |
|---:|---|---|---|---|---|---|
| 1 | `profile` | `enum` | `dropdown` | `general` | `incremental_strict` | `--profile` |
| 2 | `workspace_id` | `string` | `text` | `filter` | `default` | `--workspace` |
| 3 | `target_scope` | `string` | `text` | `filter` | `None` | `--target` |
| 4 | `selected_entity_types` | `string` | `text` | `filter` | `None` | `--entity-types` |
| 5 | `selected_source_stages` | `string` | `text` | `filter` | `None` | `--source-stages` |
| 6 | `merge_conflict_policy` | `enum` | `dropdown` | `filter` | `hold_and_flag` | `--conflict-policy` |
| 7 | `survivor_selection_policy` | `enum` | `dropdown` | `discovery` | `highest_confidence_then_oldest` | `--survivor-policy` |
| 8 | `normalizer_version_pin` | `string` | `text` | `probe` | `43.1.0` | `--norm-version` |
| 9 | `similarity_threshold` | `decimal` | `number` | `timing` | `0.78` | `--sim-threshold` |
| 10 | `exact_confidence_floor` | `decimal` | `number` | `timing` | `0.95` | `--exact-floor` |
| 11 | `structured_confidence_floor` | `decimal` | `number` | `timing` | `0.85` | `--struct-floor` |
| 12 | `batch_size` | `integer` | `number` | `timing` | `200` | `--batch-size` |
| 13 | `max_records_per_run` | `integer` | `number` | `timing` | `5000` | `--max-records` |
| 14 | `history_retention_days` | `integer` | `number` | `timing` | `90` | `--retention-days` |
| 15 | `enable_deduplication` | `boolean` | `toggle` | `general` | `True` | `--enable-dedup` |
| 16 | `dry_run` | `boolean` | `toggle` | `general` | `False` | `--dry-run` |
| 17 | `resume_from_checkpoint` | `boolean` | `toggle` | `general` | `True` | `--resume` |
| 18 | `include_domain_dns` | `boolean` | `toggle` | `filter` | `True` | `--inc-dns` |
| 19 | `include_network` | `boolean` | `toggle` | `filter` | `True` | `--inc-network` |
| 20 | `include_web` | `boolean` | `toggle` | `filter` | `True` | `--inc-web` |
| 21 | `include_js_api` | `boolean` | `toggle` | `filter` | `True` | `--inc-js-api` |
| 22 | `include_tech_infra` | `boolean` | `toggle` | `filter` | `True` | `--inc-tech-infra` |
| 23 | `include_providers_tools` | `boolean` | `toggle` | `filter` | `True` | `--inc-providers-tools` |
| 24 | `include_evidence_history` | `boolean` | `toggle` | `filter` | `True` | `--inc-evidence` |
| 25 | `strict_url_port_preservation` | `boolean` | `toggle` | `probe` | `True` | `--keep-ports` |
| 26 | `preserve_url_fragment_when_meaningful` | `boolean` | `toggle` | `probe` | `True` | `--keep-fragments` |
| 27 | `preserve_query_param_names` | `boolean` | `toggle` | `probe` | `True` | `--keep-params` |
| 28 | `preserve_http_method_distinction` | `boolean` | `toggle` | `probe` | `True` | `--keep-methods` |
| 29 | `preserve_software_version_distinction` | `boolean` | `toggle` | `probe` | `True` | `--keep-versions` |
| 30 | `preserve_port_protocol_distinction` | `boolean` | `toggle` | `probe` | `True` | `--keep-proto-ports` |
| 31 | `enable_idn_punycode_normalization` | `boolean` | `toggle` | `probe` | `True` | `--norm-idn` |
| 32 | `enable_ipv6_compression` | `boolean` | `toggle` | `probe` | `True` | `--norm-ipv6` |
| 33 | `enable_exact_matching` | `boolean` | `toggle` | `discovery` | `True` | `--exact-match` |
| 34 | `enable_structured_matching` | `boolean` | `toggle` | `discovery` | `True` | `--struct-match` |
| 35 | `enable_source_aware_matching` | `boolean` | `toggle` | `discovery` | `True` | `--source-match` |
| 36 | `enable_content_hash_matching` | `boolean` | `toggle` | `discovery` | `True` | `--hash-match` |
| 37 | `enable_similarity_candidates` | `boolean` | `toggle` | `discovery` | `True` | `--sim-candidates` |
| 38 | `auto_associate_exact` | `boolean` | `toggle` | `discovery` | `True` | `--auto-exact` |
| 39 | `auto_associate_structured` | `boolean` | `toggle` | `discovery` | `True` | `--auto-struct` |
| 40 | `auto_merge_probable_matches` | `boolean` | `toggle` | `discovery` | `False` | `--auto-probable` |
| 41 | `auto_merge_similarity_candidates` | `boolean` | `toggle` | `discovery` | `False` | `--auto-similarity` |
| 42 | `enable_graph_reconciliation` | `boolean` | `toggle` | `advanced` | `True` | `--graph-reconcile` |
| 43 | `enable_search_indexing` | `boolean` | `toggle` | `advanced` | `True` | `--search-index` |
| 44 | `output_json` | `boolean` | `toggle` | `output` | `True` | `--out-json` |
| 45 | `output_markdown` | `boolean` | `toggle` | `output` | `True` | `--out-md` |
| 46 | `output_html` | `boolean` | `toggle` | `output` | `True` | `--out-html` |
| 47 | `output_csv` | `boolean` | `toggle` | `output` | `True` | `--out-csv` |
| 48 | `require_manual_merge_confirmation` | `boolean` | `toggle` | `advanced` | `True` *(LOCKED)* | `--guard-confirm-merge` |
| 49 | `forbid_destructive_obs_deletion` | `boolean` | `toggle` | `advanced` | `True` *(LOCKED)* | `--guard-keep-obs` |
| 50 | `preserve_source_provenance` | `boolean` | `toggle` | `advanced` | `True` *(LOCKED)* | `--guard-provenance` |
| 51 | `enforce_workspace_isolation` | `boolean` | `toggle` | `advanced` | `True` *(LOCKED)* | `--guard-ws-isolation` |
| 52 | `redact_secrets_in_keys` | `boolean` | `toggle` | `advanced` | `True` *(LOCKED)* | `--guard-redact` |
