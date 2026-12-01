# ReconX Stage 35 — Secret Redaction & Data Hygiene Report

## 1. Redaction Pipeline (`redact_spec_secrets` & `redact_url_userinfo`)

Before computing `content_sha256`, creating snapshots, storing in SQLite, or exporting specs:
- **URL Userinfo Removal**: Strips `username:password@` from server URLs, OAuth `tokenUrl` / `authorizationUrl` / `refreshUrl`, `externalDocs`, and `source_location` while preserving hostname/path integrity.
- **High-Confidence Credential Regex Patterns**: Scrubs `Bearer <token>`, `Basic <b64>`, JWTs (`eyJ...`), AWS Access Keys (`AKIA...`), GitHub tokens (`ghp_...`, `gho_...`), and Stripe keys (`sk_live_...` / `sk_test_...`) anywhere in string fields.
- **Context-Aware Example & Parameter Default Scrubbing**: Scrubs non-placeholder values under sensitive parameter/example/default keys matching `SENSITIVE_PARAM_NAMES` (`authorization`, `x-api-key`, `api_key`, `token`, `secret`, `password`, etc.) or `SECRET_KEYWORDS` (reused from `reconx.core.horizon.snapshot_manager`). Placeholder docs (`<YOUR_TOKEN>`, `YOUR_API_KEY`) remain preserved cleanly.

## 2. Operational Hygiene Rules

- Controlled by explicit toggle `enable_secret_redaction` (ON by default in all 6 profiles).
- `redacted_secrets_count` is recorded per `NormalizedSpecDocument` so analysts know redaction took place without exposing raw credentials.
- Documented operations are never executed; Authorization/cookie values inside HTTP retrieval headers remain memory-only and are never written to snapshots or exports.
