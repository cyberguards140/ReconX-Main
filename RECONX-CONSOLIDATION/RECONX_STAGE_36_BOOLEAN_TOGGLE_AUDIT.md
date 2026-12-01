# ReconX Stage 36 — Boolean Toggle & Tri-State Provenance Audit

## 1. Tri-State Semantics (`ConfigValueSource`)

Every one of Stage 36's `31` boolean options avoids naive truthy/falsy coercion:
- `not_provided`: CLI default `None` / omitted from API `explicit_options` -> resolves from active profile (`INHERITED_DEFAULT`).
- `explicitly_on`: CLI `--flag` / API `true` / UI toggled ON (`state.toolExplicit['api_parameters'][id] = true`) -> `EXPLICITLY_ON`.
- `explicitly_off`: CLI `--no-flag` / API `false` / UI toggled OFF -> `EXPLICITLY_OFF`.

## 2. Mandatory Non-Overridable Safeguard Verification

All `5` mandatory redaction booleans (`redact_query_values`, `redact_header_values`, `redact_cookie_values`, `redact_example_values`, `redact_body_examples`) override `False` attempts across:
1. `resolve_stage36_config` (Python API) — tested in `test_registry_tristate_booleans_cli_api_and_dashboard_v2` and `test_mandatory_redaction_cannot_be_overridden_and_blocks_all_secrets`.
2. CLI (`reconx api-parameters build --no-redact-query`) — verified warning logged and secret redacted from stdout.
3. REST API (`POST /api/v1/api-parameters/build` with `"redact_query_values": false`) — verified HTTP `200`, warning returned in `warnings`, and CSV export redacted.
4. Dashboard V2 (`toggleToolParam` `MANDATORY_GUARDS`) — keeps toggle `on` visually and alerts operator via toast notice.
