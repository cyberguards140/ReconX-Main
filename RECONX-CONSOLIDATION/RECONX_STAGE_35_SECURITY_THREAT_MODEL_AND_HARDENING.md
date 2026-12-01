# ReconX Stage 35 — Security Threat Model & Hardening Report

## 1. Threat Vectors & Mitigations

| Threat / Attack Class | Stage 35 Defense Mechanism | File Location | Verification Test |
|---|---|---|---|
| **SSRF (Localhost, RFC1918, Cloud Metadata)** | `validate_retrieval_url` blocks `127.0.0.0/8`, `localhost`, `169.254.169.254`, `0.0.0.0`, `::`, `10/8`, `172.16/12`, `192.168/16`, non-HTTP/HTTPS schemes, and metadata IPs even in lab mode. | `security.py` | `test_ssrf_and_dns_rebinding_blocks` |
| **DNS Rebinding** | Pre-request `socket.getaddrinfo` checks all resolved A/AAAA IPs against private/link-local/reserved ranges. | `security.py` | `test_ssrf_and_dns_rebinding_blocks` |
| **HTTP Redirect SSRF Bypass** | Client sets `follow_redirects=False` and re-runs `validate_retrieval_url` manually on each redirect hop up to `max_redirects`. | `discovery.py` | `test_redirect_to_internal_ssrf_blocked` |
| **Remote / File `$ref` SSRF & LFI** | External HTTP & file `$ref` pointers never trigger automatic fetch/read; stored as `UNRESOLVED_EXTERNAL_BLOCKED`. | `ref_resolver.py` | `test_json_schema_draft_detection_and_internal_ref_resolution` |
| **Malicious YAML Tags / Alias Bombs** | Custom `_BoundedSafeLoader` (subclass of `yaml.SafeLoader`) + regex tag guard + anchor/alias ratio & node limits. | `security.py` | `test_malicious_yaml_bombs_custom_tags_and_depth_bounds` |
| **Local Path Traversal / Symlink Escape** | `validate_local_import_path` resolves symlinks & enforces `resolved.relative_to(base_resolved)`. | `security.py` | `test_path_traversal_and_oversized_import_blocked` |
| **Unauthenticated API Exposure** | `Depends(get_current_user)` & `Depends(require_operator)` enforced on all routes. | `api/routes/api_schema.py` | `test_fastapi_api_schema_routes_auth_and_flows` |
| **Stored/Reflected XSS in Exports & UI** | `html.escape` on all HTML output + `escapeHtml` in Dashboard V2 + `nosniff`. | `exporter.py`, `dashboard` | `test_secret_redaction_and_html_xss_escaping` |
| **Passive Violation** | `enable_retrieval=False` & `enable_candidate_probing=False` by default. | `catalogue.py`, `discovery.py` | `test_passive_by_default_and_controlled_http_retrieval` |
