# ReconX Stage 37 — Client Config & Call-Site Extraction Report

## 1. Supported Client Libraries & Patterns
`ingestion.py` extracts both upstream Stage 33 `HttpClientPatternRecognizer` findings and direct JS client/call-site patterns (bounded by `max_call_sites_per_asset`):
- **Client Instances (`FrontendApiClientRecord`)**:
  - `axios.create({ baseURL: "...", headers: { ... } })` parsed with `_extract_brace_body()` balanced-brace scanning (handles nested header objects and identifier constants like `API_ROOT`).
  - Global base URL constants (`API_BASE`, `API_ROOT`, `ROOT_URL`, `BASE_URL`, `API_URL`, `ENDPOINT_BASE`, `API_ORIGIN`).
  - Only **normalized header names** are stored (`redact_header_names_only`); header values are never persisted (`is_redacted=True`).
- **Call Sites (`FrontendApiCallSiteRecord`)**:
  - `fetch(url, { method: ... })`
  - Client instances & common libraries: `axios.*`, custom `apiClient.*`, `$.ajax` / `jquery_ajax`, `ky.*`, `got.*`, `this.http.*` (`angular_http`)
  - `xhr.open(method, url)` (`xmlhttprequest`)
  - `new WebSocket(url)` & `new EventSource(url)`
  - GraphQL refs (`graphql_query` / `graphql_mutation` / `graphql_subscription` from Stage 33)

## 2. Safe Call-Site Excerpts
Every call-site snippet passes through `redact_excerpt(..., max_len=config.max_evidence_excerpt_length)` stripping `Bearer` tokens, JWTs, API keys, AWS `AKIA`, GitHub `ghp_`, Stripe `sk_live_`, query parameter values, HTTP basic userinfo, and custom `sensitive_parameter_names`.
