# ReconX Stage 35 — Boolean Toggle Audit Report

## 1. Four-State Provenance Resolution Model

Every Stage 35 boolean field in `ApiSchemaConfig` defaults to `Optional[bool] = None` until `resolve_stage35_config` resolves exact runtime provenance (`ResolvedFlag`):
- `ConfigValueSource.INHERITED_DEFAULT`: Caller omitted the toggle (`None` / unset CLI option / untouched Dashboard toggle); inherits profile default.
- `ConfigValueSource.EXPLICITLY_ON`: Caller explicitly passed `True` (CLI `--flag`, API `explicit_options`, Dashboard clicked ON).
- `ConfigValueSource.EXPLICITLY_OFF`: Caller explicitly passed `False` (CLI `--no-flag`, API `explicit_options`, Dashboard clicked OFF), overriding even an ON profile default (tested with `enable_validation=False` under `deep_schema_audit`).

## 2. All 21 Audited Boolean Toggles

| Boolean Parameter | Dashboard Toggle | CLI `--flag / --no-flag` | REST `explicit_options` | Passive Default |
|---|---|---|---|---|
| `enable_discovery` | Toggle ON/OFF | Supported | Supported | `True` |
| `enable_retrieval` | Toggle ON/OFF | `--retrieve/--no-retrieve` | Supported | `False` |
| `enable_candidate_probing` | Toggle ON/OFF | `--probe-candidates/--no-probe-candidates` | Supported | `False` |
| `enable_local_import` | Toggle ON/OFF | `--local-import/--no-local-import` | Supported | `True` |
| `enable_yaml_parsing` | Toggle ON/OFF | `--yaml/--no-yaml` | Supported | `True` |
| `enable_swagger2` | Toggle ON/OFF | `--swagger2/--no-swagger2` | Supported | `True` |
| `enable_openapi31` | Toggle ON/OFF | `--openapi31/--no-openapi31` | Supported | `True` |
| `enable_openapi32` | Toggle ON/OFF | `--openapi32/--no-openapi32` | Supported | `True` |
| `enable_json_schema` | Toggle ON/OFF | `--json-schema/--no-json-schema` | Supported | `True` |
| `enable_internal_ref_resolution` | Toggle ON/OFF | `--resolve-internal-refs/--no-resolve-internal-refs` | Supported | `True` |
| `enable_external_ref_resolution` | Toggle ON/OFF | Explicit override / API | Supported | `False` |
| `enable_validation` | Toggle ON/OFF | `--validate/--no-validate` | Supported | `True` |
| `enable_stage34_correlation` | Toggle ON/OFF | `--correlate-stage34/--no-correlate-stage34` | Supported | `True` |
| `enable_stage33_asset_linking` | Toggle ON/OFF | `--link-js-assets/--no-link-js-assets` | Supported | `True` |
| `enable_graph_projection` | Toggle ON/OFF | `--graph/--no-graph` | Supported | `True` |
| `enable_snapshot_history` | Toggle ON/OFF | `--snapshot/--no-snapshot` | Supported | `True` |
| `enable_diffing` | Toggle ON/OFF | Explicit override / API | Supported | `True` |
| `enable_secret_redaction` | Toggle ON/OFF | `--redact-secrets/--no-redact-secrets` | Supported | `True` |
| `allow_private_network` | Toggle ON/OFF | `--allow-private/--no-allow-private` | Supported | `False` |
| `follow_redirects` | Toggle ON/OFF | `--follow-redirects/--no-follow-redirects` | Supported | `False` |
| `include_external_servers` | Toggle ON/OFF | Explicit override / API | Supported | `False` |
