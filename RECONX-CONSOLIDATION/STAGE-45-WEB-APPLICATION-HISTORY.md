# STAGE 45 — Web Application History

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Origins, URLs, Redirects, Status & Response Metadata

Captures `new_origin`, `new_url`, `new_page`, `url_no_longer_observed`, `changed_http_status`, `changed_redirect_target`, `changed_response_headers`, and `changed_content_hash`, filtering volatile response headers via `VOLATILE_HEADER_KEYS`.
