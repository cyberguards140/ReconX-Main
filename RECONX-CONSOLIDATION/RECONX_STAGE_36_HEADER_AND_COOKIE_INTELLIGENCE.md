# ReconX Stage 36 — Header & Cookie Parameter Intelligence Report

## 1. Header & Cookie Separation (`src/reconx/core/api_parameters/headers_cookies.py`)

`HeaderCookieAnalyzer` extracts header and cookie names cleanly from Stage 24 HTTP observations and Stage 35 API specifications while strictly suppressing secret values (`is_redacted=True`):

- **Categories (`HeaderCookieCategory`)**: `authentication`, `session`, `content_negotiation`, `caching`, `proxy`, `standard_http`, `custom`, `application_specific`, `unknown`.
- **Headers**: Retains `original_name` (`X-Request-Id`, `Authorization`) and lowercase `normalized_name`; high-risk auth/token/cookie headers redact to `[REDACTED]` and general header values redact to `[OBSERVED_REDACTED]`.
- **Cookies (`CookieMetadata`)**: Tracks cookie name, `category` (`session` vs `application_specific`), security attribute metadata (`cookie_secure`, `cookie_http_only`, `cookie_same_site`, `cookie_domain`, `cookie_path`), and always sets `default_value_redacted="[REDACTED]"` and `is_redacted=True`.
- **Dedicated Persistence & Queries**: Persisted in `api_param_header_cookies` (FK to `api_param_records.param_key_id`), queryable via `reconx api-parameters headers-cookies` and `GET /api/v1/api-parameters/sessions/{id}/headers-cookies?kind=header|cookie`.
