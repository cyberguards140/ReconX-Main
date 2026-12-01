# ReconX Stage 35 — HTTP Retrieval & Anti-SSRF Defense Report

## 1. Controlled Read-Only Method Enforcement

`SafeSpecRetriever` (`src/reconx/core/api_schema/discovery.py`) performs **only HTTP GET/HEAD operations** for schema retrieval (`User-Agent: ReconX-SchemaIntel/3.5.0`). Stage 35 never executes documented POST/PUT/PATCH/DELETE API operations.

## 2. Pre-Request & Per-Hop Redirect SSRF / DNS-Rebinding Validation

Every target URL and every HTTP `301/302/303/307/308` redirect target goes through `validate_retrieval_url` (`src/reconx/core/api_schema/security.py`), reusing `reconx.core.scope.is_restricted_target_address`, `ScopeEvaluator`, `normalize_target`, and `reconx.core.utils.http_client.is_private_ip`:
- Rejects non-HTTP/HTTPS schemes (`file://`, `ftp://`, `gopher://`), control/CRLF characters, and embedded userinfo credentials (`user:pass@host`).
- Unconditionally blocks cloud metadata (`169.254.169.254`, `169.254.*`, `metadata.google.internal`) and unspecified addresses (`0.0.0.0`, `::`), even when `allow_private_network=True`.
- Resolves hostnames via `socket.getaddrinfo` prior to each request/hop and rejects any resolved link-local, multicast, unspecified, loopback, or RFC1918 IP (unless `allow_private_network=True` AND matching `authorized_lab_cidrs` / lab scope).
- Disables implicit httpx auto-redirect (`follow_redirects=False` on client) and re-validates every hop manually up to `max_redirects`.
- Enforces `max_spec_size_bytes` via streaming chunk byte accounting and explicitly rejects HTML UI responses (`text/html`, `application/xhtml`) as `UNSUPPORTED_CONTENT_TYPE`.
