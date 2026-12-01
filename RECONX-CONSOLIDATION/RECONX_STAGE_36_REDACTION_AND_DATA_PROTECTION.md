# ReconX Stage 36 — Redaction & Data Protection Report

## 1. Non-Overridable Mandatory Secret Redaction

Per Sections 15.5, 19, and 20, all five Stage 36 redaction flags in `MANDATORY_REDACTION_FLAGS`:
- `redact_query_values`
- `redact_header_values`
- `redact_cookie_values`
- `redact_example_values`
- `redact_body_examples`

are enforced **ALWAYS ON** across four independent defense layers:
1. **`resolve_stage36_config` (`catalogue.py`)**: Any explicit override or config object setting any of the 5 flags to `False` is forcibly overridden to `True` (`ConfigValueSource.EXPLICITLY_ON`) with an explicit audit warning appended to `ParameterSession.warnings`.
2. **Collection & Value Summaries (`security.py`, `query_string.py`, `headers_cookies.py`, `body_extractor.py`)**:
   - `redact_url_query_values`: Strips URL `user:pass@` userinfo and replaces non-empty `&`/`;` separated query values with `[REDACTED]`.
   - `redact_parameter_value`: Replaces sensitive values and secret signatures (`Bearer ...`, `Basic ...`, `eyJ...` JWTs, `AKIA...` AWS keys, `ghp_...`, `sk_live_...`, `-----BEGIN ... PRIVATE KEY-----`) with `[REDACTED]`; benign scalar values store only `<int>`, `<bool>`, or `<len:N>`.
   - `redact_header_value` & `analyze_cookie`: Force `[REDACTED]` / `[OBSERVED_REDACTED]` and `is_redacted=True`.
3. **Database & API Responses**: Only redacted summaries and redacted URLs are written to SQLite `api_param_*` tables or returned via `/api/v1/api-parameters/*`.
4. **Dashboard V2 UI Guard (`toggleToolParam`)**: Prevents disabling any of the 5 mandatory guard toggles and displays an enforcement toast notification.
