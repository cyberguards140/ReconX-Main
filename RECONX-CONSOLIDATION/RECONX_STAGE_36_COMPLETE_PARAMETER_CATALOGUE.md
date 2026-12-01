# ReconX Stage 36 — Complete Stage 36 Configuration Parameter Catalogue

**Subsystem ID**: `api_parameters` (`ToolParameterSchema`, version `3.6.0`)  
**Counts Verified**: `42` total parameters | `31` boolean toggles | `11` non-boolean parameters | `42` supported | `0` unsupported  

## Complete 42-Parameter Matrix

| # | Parameter ID | CLI Flag | Type / Control | Default | Group |
|---:|---|---|---|---|---|
| 1 | `api_parameters.profile` | `-p / --profile` | enum / dropdown | `passive_standard` | `general` |
| 2 | `api_parameters.enable_parameter_intelligence` | `--param-intel / --no-param-intel` | boolean / toggle | `True` | `discovery` |
| 3 | `api_parameters.enable_query_string_extraction` | `--query-strings / --no-query-strings` | boolean / toggle | `True` | `discovery` |
| 4 | `api_parameters.enable_js_parameter_extraction` | `--js-params / --no-js-params` | boolean / toggle | `True` | `discovery` |
| 5 | `api_parameters.enable_spec_parameter_extraction` | `--spec-params / --no-spec-params` | boolean / toggle | `True` | `discovery` |
| 6 | `api_parameters.enable_html_form_extraction` | `--form-params / --no-form-params` | boolean / toggle | `True` | `discovery` |
| 7 | `api_parameters.enable_http_metadata_correlation` | `--http-meta / --no-http-meta` | boolean / toggle | `True` | `discovery` |
| 8 | `api_parameters.enable_graphql_extraction` | `--graphql-params / --no-graphql-params` | boolean / toggle | `True` | `discovery` |
| 9 | `api_parameters.enable_historical_ingestion` | `--historical-params / --no-historical-params` | boolean / toggle | `True` | `discovery` |
| 10 | `api_parameters.query_decoding_policy` | `--query-decoding` | enum / dropdown | `safe_utf8` | `general` |
| 11 | `api_parameters.unicode_normalization_policy` | `--unicode-norm` | enum / dropdown | `NFC` | `general` |
| 12 | `api_parameters.case_comparison_policy` | `--case-policy` | enum / dropdown | `case_insensitive_key` | `filter` |
| 13 | `api_parameters.duplicate_handling_policy` | `--duplicate-policy` | enum / dropdown | `preserve_all_occurrences` | `filter` |
| 14 | `api_parameters.enable_array_notation` | `--array-notation / --no-array-notation` | boolean / toggle | `True` | `general` |
| 15 | `api_parameters.enable_nested_key_notation` | `--nested-notation / --no-nested-notation` | boolean / toggle | `True` | `general` |
| 16 | `api_parameters.max_structural_path_depth` | `--max-depth` | integer / number | `16` (`2..64`) | `advanced` |
| 17 | `api_parameters.max_parameters_per_endpoint` | `--max-params-endpoint` | integer / number | `250` (`10..5000`) | `timing` |
| 18 | `api_parameters.max_occurrences_per_document` | `--max-occurrences` | integer / number | `5000` (`50..50000`) | `timing` |
| 19 | `api_parameters.enable_sensitivity_classification` | `--classify-sensitivity / --no-classify-sensitivity` | boolean / toggle | `True` | `advanced` |
| 20 | `api_parameters.enable_type_normalization` | `--normalize-types / --no-normalize-types` | boolean / toggle | `True` | `general` |
| 21 | `api_parameters.enable_requiredness_inference` | `--infer-required / --no-infer-required` | boolean / toggle | `True` | `general` |
| 22 | `api_parameters.enable_unknown_classification` | `--retain-unknown / --no-retain-unknown` | boolean / toggle | `True` | `general` |
| 23 | `api_parameters.min_confidence_threshold` | `--min-confidence` | decimal / number | `0.25` (`0.0..1.0`) | `filter` |
| 24 | `api_parameters.custom_sensitive_names` | `--sensitive-name` | string_list / repeatable | `None` | `advanced` |
| 25 | `api_parameters.enable_method_matching` | `--match-method / --no-match-method` | boolean / toggle | `True` | `filter` |
| 26 | `api_parameters.enable_location_matching` | `--match-location / --no-match-location` | boolean / toggle | `True` | `filter` |
| 27 | `api_parameters.enable_structural_path_matching` | `--match-path / --no-match-path` | boolean / toggle | `True` | `filter` |
| 28 | `api_parameters.enable_type_conflict_detection` | `--detect-conflicts / --no-detect-conflicts` | boolean / toggle | `True` | `filter` |
| 29 | `api_parameters.enable_ambiguity_preservation` | `--preserve-ambiguity / --no-preserve-ambiguity` | boolean / toggle | `True` | `advanced` |
| 30 | `api_parameters.redact_query_values` | `--redact-query / --no-redact-query` | boolean / toggle [GUARD] | `True` | `advanced` |
| 31 | `api_parameters.redact_header_values` | `--redact-headers / --no-redact-headers` | boolean / toggle [GUARD] | `True` | `advanced` |
| 32 | `api_parameters.redact_cookie_values` | `--redact-cookies / --no-redact-cookies` | boolean / toggle [GUARD] | `True` | `advanced` |
| 33 | `api_parameters.redact_example_values` | `--redact-examples / --no-redact-examples` | boolean / toggle [GUARD] | `True` | `advanced` |
| 34 | `api_parameters.redact_body_examples` | `--redact-body-examples / --no-redact-body-examples` | boolean / toggle [GUARD] | `True` | `advanced` |
| 35 | `api_parameters.enable_history_comparison` | `--history / --no-history` | boolean / toggle | `True` | `output` |
| 36 | `api_parameters.enable_snapshot_creation` | `--snapshots / --no-snapshots` | boolean / toggle | `True` | `output` |
| 37 | `api_parameters.enable_renamed_candidate_detection` | `--detect-renames / --no-detect-renames` | boolean / toggle | `True` | `output` |
| 38 | `api_parameters.history_retention_limit` | `--retention-limit` | integer / number | `50` (`1..1000`) | `timing` |
| 39 | `api_parameters.include_provenance` | `--include-provenance / --no-include-provenance` | boolean / toggle | `True` | `output` |
| 40 | `api_parameters.include_source_locations` | `--include-sources / --no-include-sources` | boolean / toggle | `True` | `output` |
| 41 | `api_parameters.include_confidence` | `--include-confidence / --no-include-confidence` | boolean / toggle | `True` | `output` |
| 42 | `api_parameters.include_change_history` | `--include-history / --no-include-history` | boolean / toggle | `True` | `output` |
