# ReconX Stage 35 — Complete Parameter Catalogue

**Tool / Subsystem ID**: `api_schema`  
**Registry Registration**: `parameter_registry.get_schema("api_schema")` (`list_subsystem_schemas()`)  
**Stage 5 Compatibility**: Registered via dedicated subsystem catalogue on `UniversalParameterRegistry` so `list_schemas()` preserves exact `23` CLI binary tools (`272` parameters / `144` booleans) required by `test_stage5_parameters.py`.  
**Totals**: `34` parameters (`21` boolean toggles, `13` non-boolean inputs/enums/lists/bounds), `100%` supported.

## Full Parameter Inventory (`src/reconx/core/api_schema/catalogue.py`)

| Parameter ID | Type | Control | Group | CLI Flag(s) | Default | Range / Choices |
|---|---|---|---|---|---|---|
| `api_schema.profile` | `enum` | `dropdown` | `general` | `-p` / `--profile` | `passive_local` | 6 profiles |
| `api_schema.base_import_dir` | `directory` | `path_input` | `target` | `--base-dir` | `None` | Valid path root |
| `api_schema.allowed_domains` | `string_list` | `repeatable_input` | `target` | `--allowed-domain` | `None` | Domain list |
| `api_schema.candidate_paths` | `string_list` | `repeatable_input` | `discovery` | `--candidate-path` | `None` | Path list |
| `api_schema.enable_discovery` | `boolean` | `toggle` | `discovery` | `--discovery` | `True` | Tri-state bool |
| `api_schema.enable_retrieval` | `boolean` | `toggle` | `network` | `--retrieve/--no-retrieve` | `False` | Tri-state bool |
| `api_schema.enable_candidate_probing` | `boolean` | `toggle` | `probe` | `--probe-candidates/--no-probe-candidates` | `False` | Tri-state bool |
| `api_schema.enable_local_import` | `boolean` | `toggle` | `discovery` | `--local-import/--no-local-import` | `True` | Tri-state bool |
| `api_schema.enable_yaml_parsing` | `boolean` | `toggle` | `general` | `--yaml/--no-yaml` | `True` | Tri-state bool |
| `api_schema.enable_swagger2` | `boolean` | `toggle` | `general` | `--swagger2/--no-swagger2` | `True` | Tri-state bool |
| `api_schema.enable_openapi31` | `boolean` | `toggle` | `general` | `--openapi31/--no-openapi31` | `True` | Tri-state bool |
| `api_schema.enable_openapi32` | `boolean` | `toggle` | `general` | `--openapi32/--no-openapi32` | `True` | Tri-state bool |
| `api_schema.enable_json_schema` | `boolean` | `toggle` | `general` | `--json-schema/--no-json-schema` | `True` | Tri-state bool |
| `api_schema.enable_internal_ref_resolution` | `boolean` | `toggle` | `general` | `--resolve-internal-refs/--no-resolve-internal-refs` | `True` | Tri-state bool |
| `api_schema.enable_external_ref_resolution` | `boolean` | `toggle` | `network` | `--resolve-external-refs` | `False` | Tri-state bool |
| `api_schema.enable_validation` | `boolean` | `toggle` | `general` | `--validate/--no-validate` | `True` | Tri-state bool |
| `api_schema.enable_stage34_correlation` | `boolean` | `toggle` | `filter` | `--correlate-stage34/--no-correlate-stage34` | `True` | Tri-state bool |
| `api_schema.enable_stage33_asset_linking` | `boolean` | `toggle` | `filter` | `--link-js-assets/--no-link-js-assets` | `True` | Tri-state bool |
| `api_schema.enable_graph_projection` | `boolean` | `toggle` | `output` | `--graph/--no-graph` | `True` | Tri-state bool |
| `api_schema.enable_snapshot_history` | `boolean` | `toggle` | `output` | `--snapshot/--no-snapshot` | `True` | Tri-state bool |
| `api_schema.enable_diffing` | `boolean` | `toggle` | `output` | `--diff` | `True` | Tri-state bool |
| `api_schema.enable_secret_redaction` | `boolean` | `toggle` | `advanced` | `--redact-secrets/--no-redact-secrets` | `True` | Tri-state bool |
| `api_schema.allow_private_network` | `boolean` | `toggle` | `advanced` | `--allow-private/--no-allow-private` | `False` | Tri-state bool |
| `api_schema.follow_redirects` | `boolean` | `toggle` | `network` | `--follow-redirects/--no-follow-redirects` | `False` | Tri-state bool |
| `api_schema.include_external_servers` | `boolean` | `toggle` | `filter` | `--include-external-servers` | `False` | Tri-state bool |
| `api_schema.max_spec_size_bytes` | `integer` | `number` | `timing` | `--max-bytes` | `5242880` | `1024..52428800` |
| `api_schema.max_yaml_depth` | `integer` | `number` | `advanced` | `--max-depth` | `32` | `4..128` |
| `api_schema.max_yaml_nodes` | `integer` | `number` | `advanced` | `--max-nodes` | `50000` | `100..500000` |
| `api_schema.max_ref_depth` | `integer` | `number` | `advanced` | `--max-ref-depth` | `16` | `1..64` |
| `api_schema.max_ref_expansions` | `integer` | `number` | `advanced` | `--max-ref-expansions` | `5000` | `10..100000` |
| `api_schema.max_candidate_paths` | `integer` | `number` | `probe` | `--max-candidates` | `25` | `0..200` |
| `api_schema.max_redirects` | `integer` | `number` | `network` | `--max-redirects` | `3` | `0..10` |
| `api_schema.request_timeout_seconds` | `decimal` | `number` | `timing` | `-t` / `--timeout` | `10.0` | `1.0..60.0` |
| `api_schema.max_concurrency` | `integer` | `number` | `timing` | `--concurrency` | `4` | `1..20` |
