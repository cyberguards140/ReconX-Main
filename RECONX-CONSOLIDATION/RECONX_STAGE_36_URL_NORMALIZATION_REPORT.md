# ReconX Stage 36 — URL & Parameter Normalization Report

## 1. Normalization Policies (`src/reconx/core/api_parameters/query_string.py`)

| Policy Dimension | Enum & Allowed Modes | Behavior Verified |
|---|---|---|
| Query Percent-Decoding | `QueryDecodingPolicy`: `safe_utf8` (default), `strict_single_pass`, `raw_preserve` | `raw_preserve` keeps `%66oo` verbatim; `strict_single_pass` uses single-pass `unquote(..., errors="replace")` (never double-decoding); `safe_utf8` decodes `+` via `unquote_plus` cleanly. |
| Unicode Normalization | `UnicodeNormalizationPolicy`: `NFC` (default), `NFKC`, `none` | Tested on ligature `%EF%AC%81lter`: `NFC` preserves `"ﬁlter"`, whereas `NFKC` folds compatibility characters to `"filter"`. |
| Key Case Comparison | `CaseComparisonPolicy`: `case_insensitive_key` (default), `case_sensitive` | `original_name` always retains original case (`UserId`), while comparison `normalized_name` and `group_key` either fold (`userid`) or preserve (`UserId` and `userid` kept separate). |
| Path Placeholder Normalization | `extract_path_parameters_from_url` | Recognizes `{id}`, `:id`, `<id>`, and `${id}` path segments, marking location `PATH` and requiredness `INFERRED_REQUIRED`. |
| Control Character & Length Clamping | `sanitize_param_name` | Strips ASCII control chars `< 32` and `0x7f` and clamps names cleanly at `512` characters. |
| Redacted URL Projection | `redact_url_query_values` | Strips URL `user:pass@` userinfo and rewrites non-empty query values to `[REDACTED]` preserving key names, empty keys (`empty=`), and `&`/`;` separators. |
