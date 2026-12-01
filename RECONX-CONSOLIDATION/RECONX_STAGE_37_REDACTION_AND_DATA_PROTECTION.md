# ReconX Stage 37 — Redaction & Data Protection Report

**Module:** `src/reconx/core/app_communication/security.py` (`216` lines)

## 1. Mandatory Guards
Four boolean controls (`redact_secrets`, `redact_dashboard_previews`, `redact_exports`, `safe_source_excerpts`) are non-overridable across Python, CLI, REST API, and Dashboard V2.

## 2. Redaction Enforcement Across All Vectors
1. **Inline JS Excerpts (`redact_excerpt`)**:
   - Strips `Authorization`, `X-API-Key`, `X-Auth-Token`, `Cookie`, `Set-Cookie` literal assignments.
   - Strips `Bearer` / `Basic` tokens, quoted `token/password/secret/api_key/client_secret` values, JWTs (`eyJ...`), AWS `AKIA...`, GitHub `ghp_...`..`ghr_...`, Stripe `sk_live_...`/`sk_test_...`.
   - Masks query-string secret parameters inside JS literals (`?api_key=...`, `?admin_pin=...`) including custom `sensitive_parameter_names`, plus `http(s)://user:pass@` credentials.
   - Strips ASCII control characters and clamps snippets to `max_evidence_excerpt_length` (hard cap `2000` chars).
2. **URLs (`sanitize_source_location` -> `redact_url_query_values`)**: Strips URL userinfo and replaces query values with `[REDACTED]` while retaining key structure.
3. **Client Headers (`redact_header_names_only`)**: Retains only header key names (e.g., `X-Client-Version`), never values.
4. **Verification**: `test_stage37_secret_redaction_xss_csv_and_traversal` passed even with all 4 privacy overrides set `False`.
