# ReconX Stage 37 — Complete Parameter Catalogue (`app_communication`)

**Schema Version:** `3.7.0` | **Total Parameters:** `53` | **Booleans:** `34` | **Non-Booleans:** `19` | **Supported:** `53 / 53`  
**Groups (`6`):** `advanced`, `discovery`, `filter`, `general`, `output`, `timing`

| Parameter ID | Type | Group | CLI Flag | Default |
|---|---|---|---|---|
| `app_communication.profile` | enum | general | `--profile` | `passive_standard` |
| `app_communication.enable_relationship_mapping` | boolean | discovery | `--comm-map` | `True` |
| `app_communication.enable_static_ref_ingestion` | boolean | discovery | `--static-refs` | `True` |
| `app_communication.enable_client_config_analysis` | boolean | discovery | `--client-config` | `True` |
| `app_communication.enable_relative_url_resolution` | boolean | discovery | `--resolve-relative` | `True` |
| `app_communication.enable_dynamic_ref_analysis` | boolean | discovery | `--dynamic-refs` | `True` |
| `app_communication.enable_application_grouping` | boolean | discovery | `--app-grouping` | `True` |
| `app_communication.enable_third_party_classification` | boolean | discovery | `--classify-third-party` | `True` |
| `app_communication.enable_http_observation_correlation` | boolean | discovery | `--correlate-http` | `True` |
| `app_communication.enable_spec_correlation` | boolean | discovery | `--correlate-specs` | `True` |
| `app_communication.enable_historical_comparison` | boolean | output | `--history` | `True` |
| `app_communication.endpoint_matching_policy` | enum | filter | `--match-policy` | `normalized_path_template` |
| `app_communication.enable_host_matching` | boolean | filter | `--match-host` | `True` |
| `app_communication.enable_origin_matching` | boolean | filter | `--match-origin` | `True` |
| `app_communication.enable_base_url_resolution` | boolean | filter | `--match-base-url` | `True` |
| `app_communication.enable_path_template_matching` | boolean | filter | `--match-path-templates` | `True` |
| `app_communication.enable_method_matching` | boolean | filter | `--match-method` | `True` |
| `app_communication.enable_api_group_matching` | boolean | filter | `--match-api-group` | `True` |
| `app_communication.enable_spec_operation_matching` | boolean | filter | `--match-spec-op` | `True` |
| `app_communication.min_confidence_threshold` | decimal | filter | `--min-confidence` | `0.25` |
| `app_communication.ambiguous_match_handling` | enum | advanced | `--ambiguous-policy` | `preserve_separate_ambiguous` |
| `app_communication.duplicate_relationship_handling` | enum | advanced | `--duplicate-policy` | `merge_identical_keep_evidence` |
| `app_communication.max_expression_depth` | integer | advanced | `--max-expr-depth` | `12` |
| `app_communication.max_resolved_fragments` | integer | advanced | `--max-fragments` | `200` |
| `app_communication.max_source_references` | integer | timing | `--max-source-refs` | `2000` |
| `app_communication.max_call_sites_per_asset` | integer | timing | `--max-call-sites` | `500` |
| `app_communication.max_relationships_per_app` | integer | timing | `--max-rels-app` | `2500` |
| `app_communication.max_graph_expansion` | integer | advanced | `--max-graph-expansion` | `500` |
| `app_communication.processing_timeout_seconds` | decimal | timing | `--timeout` | `30.0` |
| `app_communication.allow_cancellation` | boolean | general | `--allow-cancel` | `True` |
| `app_communication.max_graph_nodes` | integer | output | `--max-graph-nodes` | `400` |
| `app_communication.max_graph_edges` | integer | output | `--max-graph-edges` | `1000` |
| `app_communication.max_traversal_depth` | integer | output | `--max-depth` | `4` |
| `app_communication.include_historical_edges` | boolean | output | `--graph-historical` | `True` |
| `app_communication.include_inferred_edges` | boolean | output | `--graph-inferred` | `True` |
| `app_communication.include_third_party_relationships` | boolean | output | `--graph-third-party` | `True` |
| `app_communication.graph_min_confidence` | decimal | filter | `--graph-min-conf` | `0.25` |
| `app_communication.redact_secrets` | boolean | advanced | `--redact-secrets` | `True` *(mandatory)* |
| `app_communication.sensitive_header_names` | string_list | advanced | `--sensitive-header` | `None` |
| `app_communication.sensitive_parameter_names` | string_list | advanced | `--sensitive-param` | `None` |
| `app_communication.redact_dashboard_previews` | boolean | advanced | `--redact-dashboard` | `True` *(mandatory)* |
| `app_communication.redact_exports` | boolean | advanced | `--redact-exports` | `True` *(mandatory)* |
| `app_communication.safe_source_excerpts` | boolean | advanced | `--safe-excerpts` | `True` *(mandatory)* |
| `app_communication.max_evidence_excerpt_length` | integer | advanced | `--max-excerpt-len` | `240` |
| `app_communication.output_json` | boolean | output | `--out-json` | `True` |
| `app_communication.output_markdown` | boolean | output | `--out-md` | `True` |
| `app_communication.output_html` | boolean | output | `--out-html` | `True` |
| `app_communication.output_csv` | boolean | output | `--out-csv` | `True` |
| `app_communication.include_provenance` | boolean | output | `--include-provenance` | `True` |
| `app_communication.include_confidence` | boolean | output | `--include-confidence` | `True` |
| `app_communication.include_source_locations` | boolean | output | `--include-sources` | `True` |
| `app_communication.include_historical_changes` | boolean | output | `--include-history` | `True` |
| `app_communication.include_graph_relationships` | boolean | output | `--include-graph` | `True` |
