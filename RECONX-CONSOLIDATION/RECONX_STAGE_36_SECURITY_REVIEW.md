# ReconX Stage 36 — Security Review

## 1. Threat Model & Implemented Mitigations

| Risk Area | Mitigation Implemented | Verification Status |
|---|---|---|
| **Credential / Token Leakage** | `MANDATORY_REDACTION_FLAGS` (5 flags) forced `True` across config resolution, URL masking, value summarization, cookie/header separation, DB storage, and exports. Secret regexes redact JWTs, Bearer/Basic auth, `AKIA...`, `ghp_...`, `sk_live_...`, and private key headers. | Verified in `test_mandatory_redaction_cannot_be_overridden_and_blocks_all_secrets` |
| **Stored XSS in HTML Reports / Dashboard** | `ParameterExporter.to_html` wraps all interpolated strings in `html.escape`; Dashboard V2 wraps dynamic values in `escapeHtml(...)`; API sets `X-Content-Type-Options: nosniff`. | Verified in `test_xss_html_escaping_csv_injection_and_path_traversal_guards` |
| **CSV Formula Injection** | `sanitize_csv_cell` quotes leading `=`, `+`, `-`, `@`, `\t`, `\r` across all CSV string columns. | Verified in `test_xss_html_escaping_csv_injection_and_path_traversal_guards` |
| **Path Traversal on Exports** | `validate_safe_export_path` blocks null bytes and resolves relative containment when `base_dir` is supplied (`PermissionError`). | Verified in `test_xss_html_escaping_csv_injection_and_path_traversal_guards` |
| **XXE / XML Bombs** | `BodyPropertyExtractor.extract_from_safe_xml` uses `defusedxml.ElementTree` exclusively. | Verified in `test_bounded_dos_circular_ref_xxe_and_malformed_inputs` |
| **Algorithmic DoS / Circular `$ref`** | `BoundedRefResolver` tracks ref chains, `max_structural_path_depth` (default `16`) halts deep recursion, `max_parameters_per_endpoint` (`250`) and `max_occurrences_per_document` (`5000`) bound work, and `sanitize_param_name` clamps names at `512` chars. | Verified in `test_bounded_dos_circular_ref_xxe_and_malformed_inputs` |
| **Authentication / Authorization Bypass** | All 16 REST routes depend on `get_current_user` (read) or `require_operator` (build/cancel). Unauthenticated access returns HTTP `401`. | Verified in `test_registry_tristate_booleans_cli_api_and_dashboard_v2` |
| **Active Exploitation Scope Creep** | Zero HTTP requests sent by Stage 36, zero form submissions, zero JS eval, zero GraphQL introspection. | Architecture & code audit verified |
