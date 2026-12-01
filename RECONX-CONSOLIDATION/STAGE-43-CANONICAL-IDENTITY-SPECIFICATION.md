# STAGE 43 — Canonical Identity & Rule Specification

**Rule Catalogue:** `DEFAULT_CANONICAL_RULES` (`10` core specifications persisted to SQLite `dedup_normalization_rules`) in [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/deduplication/catalogue.py)

---

## 1. Canonical ID Generation

`canonical_id = "dedup_<type_prefix>_<sha256(workspace_id + ':' + canonical_key)[:16]>"`

- Workspace-isolated by design (`ws_alpha` and `ws_beta` never collide).
- Deterministic and reproducible across incremental runs and historical batch reconciliations.
- Version-tagged (`normalizer_version = "43.1.0"`) on every entity, normalized form, and match evaluation.

---

## 2. Non-Collapse Distinction Invariants

| Entity Pair Never Collapsed | Why Preserved |
|---|---|
| `api.example.com` vs `example.com` | Subdomains remain distinct from root domain |
| `http://host/x` vs `https://host/x` | Scheme differences remain distinct (`port`, TLS security context differ) |
| `https://host:8443/x` vs `https://host/x` | Non-default ports remain distinct (only HTTP `:80` / HTTPS `:443` stripped) |
| `GET /v1/users/{id}` vs `POST /v1/users/{id}` | HTTP method always separates API operations |
| `host:80/tcp` vs `host:443/tcp` vs `host:53/udp` | Service ports & transport protocols stay separate |
| `nginx 1.24` vs `nginx 1.24.0` vs `nginx 1.26.1` | Version tokens never fabricate `.0` patch digits or merge distinct releases |
| Same SHA-256 hash across `/v1/app.js` & `/v2/app.js` | Correlated as duplicate candidates, never falsely merged into one URL |
| `shodan:1.2.3.4` vs `censys:1.2.3.4` | Independent provider records retain distinct provider namespace & confidence |
