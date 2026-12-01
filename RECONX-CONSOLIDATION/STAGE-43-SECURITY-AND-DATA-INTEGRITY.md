# STAGE 43 — Security & Data Integrity Assessment

| Security / Integrity Requirement | Implemented Safeguard | Verified Evidence |
|---|---|---|
| No arbitrary SQL / query injection | 100% SQLAlchemy bound `:param` queries & `sanitize_workspace_id` | Tested with `'; DROP TABLE ...` inside `test_stage43_workspace_isolation_no_cross_tenant_merge_or_injection` |
| Workspace & target isolation | Canonical keys hash `(workspace_id, canonical_key)`; cross-ws merges blocked | Same hostname in `ws_alpha` vs `ws_beta` stays separate; merge fails loudly |
| No destructive merge or obs deletion | Append-only `dedup_raw_observations` (`is_immutable=1`); `confirm=True` required | Unconfirmed merge returns `PermissionError` / API `403 Forbidden` |
| Secret redaction before identity keys | `scrub_secret_query_values` scrubs `token`/`secret`/`apikey` before keying + export scrub | `?token=SECRET123` scrubbed in canonical keys & JSON/MD/HTML/CSV exports |
| XSS & CSV formula safety | `html.escape` + `X-Content-Type-Options: nosniff` + `sanitize_csv_cell` | `<script>` -> `&lt;script&gt;...`, `=CMD...` -> `'=CMD...` verified cleanly |
