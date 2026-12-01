# ReconX Stage 38 — HTTP Header Fingerprinting

## 1. Implementation (`src/reconx/core/tech_intel/ingestion.py` & `security.py`)

- Evaluates `Server`, `X-Powered-By`, `X-Generator`, `Via`, `CF-RAY`, `X-Amz-Cf-Id`, `X-Fastly-Request-Id`, `X-Akamai-Transformed`, `X-Vercel-Id`, `X-ShopId`, `X-Elastic-Product`, `X-Application-Context`, `X-Debug-Token`, `X-Runtime`, `X-Envoy-Upstream-Service-Time`, and `Content-Type` headers via `38` indexed `header_regex` rules plus Stage 24 `technology_fingerprint_engine`.
- **Sensitive Header Protection:** Before rule evaluation or excerpt capture, `sanitize_header_pair()` replaces values of `authorization`, `proxy-authorization`, `cookie`, `set-cookie`, `x-api-key`, `x-auth-token`, `x-csrf-token`, and `x-xsrf-token` with `[REDACTED]`.
- **Spoofability Awareness:** Header-only rules (`ws.nginx.header`, `ws.apache.header`, `be.express.header`, `fe.nextjs.header`, etc.) set `spoofable=True`. Without secondary HTML/JS/service corroboration, `correlator.py` caps confidence at `0.72` (`weak_indication`) and emits a `ConflictKind.SPOOF_SUSPICION` record for `web_server` and `reverse_proxy` detections.
- **Cookie-Name-Only Evaluation:** Only cookie keys (`PHPSESSID`, `csrftoken`, `JSESSIONID`, `laravel_session`, `SERVERID`, `_phoenix_key`) are inspected; cookie values are discarded and omitted from evidence and exports.
