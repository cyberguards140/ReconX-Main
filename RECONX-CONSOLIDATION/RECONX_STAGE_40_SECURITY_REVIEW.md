# ReconX Stage 40 — Security Review & Hardening Report

**Scope Audited:** `src/reconx/core/external_intel/{security,secrets_vault,persistence,exporter,providers/base}.py`, CLI, REST API, & Dashboard V2  
**Test Evidence:** [test_stage40_security_and_scale.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage40_security_and_scale.py) & [test_stage40_external_intel.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage40_external_intel.py)

---

## 1. Threat Model & Mitigated Controls
| Threat Vector | Control Implemented | Verification Status |
|---|---|---|
| Plaintext Credential Leakage in DB / Git / Logs / API | `LocalSecretVault` AES-256-GCM + external keyfile (`0o600`), zero plaintext columns in `p400_31`, masked previews (`VT-K****7788`), full-length `redact_secrets_from_text` | **PASS** |
| Silent Plaintext Fallback on Key Loss | Explicit `SecretVaultKeyError` raised on missing/corrupted/wrong master key | **PASS** |
| Secret Injection via Config Overrides | `ExternalProviderRegistry.configure_provider` & `POST /configure` reject `api_key`, `token`, `secret`, `auth_key`, `password` | **PASS** |
| SSRF / Internal Metadata Requests | `validate_outbound_provider_url` enforces HTTPS + explicit provider `allowed_hosts` + rejects RFC1918 / `127.0.0.1` / `169.254.169.254` / `::1` | **PASS** |
| Accidental Internal Asset Disclosure | `validate_outbound_identifier` blocks RFC1918, `.local`/`.internal`/`.corp`, credentialed URLs & `sensitive_domain_patterns` BEFORE calls | **PASS** |
| Unintended Public Scan Submission (`urlscan`/`vt`) | Requires simultaneous `enable_external_disclosure=True`, `enable_public_submissions=True`, `public_submission_confirmed=True` | **PASS** |
| Runaway Paid Retries / Auth Lockout Loops | HTTP `401`/`403` never retry; cost-bearing requests capped at 1 attempt (`no_cost_retries_only` mandatory) | **PASS** |
| Response Flooding / Memory DoS | `max_response_bytes` cap (`2,097,152` default), bounded `asyncio.Semaphore` & `max_pages` | **PASS** |
| Unauthenticated API Access | All 27 endpoints require `get_current_user` (`401` on anon) or `require_operator` | **PASS** |
| XSS / CSV Formula / Path Traversal / Sniffing | `escapeHtml` + `html.escape`, `sanitize_csv_cell`, `validate_safe_export_path`, `X-Content-Type-Options: nosniff` | **PASS** |
| Orphaned DB Evidence Records | SQLite `PRAGMA foreign_keys=ON` listener + `ON DELETE CASCADE` across all 9 FK tables | **PASS** |

## 2. Remediations Applied During Stage 40 Build
- **Fixed `redact_secrets_from_text` truncation bug:** Initial draft reused `redact_excerpt(max_len=4000)` which truncated `--json-out` payloads past 4,000 chars and stripped newlines; refactored so full redaction (`max_len=None` default) preserves valid multiline JSON while redacting secrets completely.
- **Fixed `ExternalIntelSession.summary_counts` serialization:** Converted `@property` to `@computed_field` so REST/CLI JSON exports always include exact `summary_counts`.
