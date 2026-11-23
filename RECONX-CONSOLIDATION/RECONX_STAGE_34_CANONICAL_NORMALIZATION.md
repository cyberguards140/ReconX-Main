# ReconX Stage 34 — Canonical Endpoint Normalization & Deduplication

## 1. Overview
API endpoints encountered in JavaScript source code, crawled pages, and historical archives appear in varied and messy representations (relative paths, variable concatenation, uppercase schemes, default port numbers, inconsistent placeholder styles `:id` vs `<id>` vs `{id}`, and redundant slashes). `CanonicalEndpointNormalizer` establishes deterministic canonical representations for deduplication and grouping.

## 2. Normalization Rules
1. **Scheme & Host Normalization**:
   - Scheme is converted to lowercase (`HTTP` -> `http`, `HTTPS` -> `https`).
   - Hostname is converted to lowercase.
   - Internationalized Domain Names (IDN) are encoded to Punycode ASCII.
   - Default ports (80 for HTTP/WS, 443 for HTTPS/WSS) are stripped.
2. **Path Cleaning & Dot Traversal**:
   - Redundant slashes are collapsed: `///api//v1///users` -> `/api/v1/users`.
   - Relative dot traversal is resolved via `posixpath.normpath`: `/api/v1/users/../orders/list` -> `/api/v1/orders/list`.
   - Trailing slashes are stripped for paths of length > 1: `/users/` -> `/users`.
   - Safe percent-encoded characters are unquoted.
3. **Parameter Placeholder Standardization**:
   - Express/Koa style `:param` -> `{param}`.
   - Flask/Django style `<param>` -> `{param}`.
   - OpenAPI style `{param}` is preserved as the canonical format.
4. **Query Parameter Sorting & Redaction**:
   - Query parameter pairs are sorted lexicographically by parameter name.
   - Sensitive tokens matching `token`, `api_key`, `secret`, `password`, `jwt`, `auth`, `bearer` have their values replaced with `[REDACTED]`.

## 3. Scope Boundary & Anti-SSRF Classification
The normalizer extracts the destination hostname/IP and classifies:
- `IN_SCOPE`: Matches the target root domain or authorized subdomains.
- `INTERNAL`: Resolves to RFC1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), loopback (`127.0.0.0/8`, `::1`), link-local, multicast, or cloud metadata (`169.254.169.254`).
- `THIRD_PARTY`: External SaaS, CDNs, or external APIs.
