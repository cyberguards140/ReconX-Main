# STAGE 45 — Content & Fingerprint Comparison

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Cryptographic Digest vs Metadata Separation

`AttributeComparator` compares SHA-256 `content_hash` values cleanly separated from URL changes, response header jitter (`Date`, `Expires`, `X-Request-Id`, `X-Trace-Id`, `CF-Ray`, `Age`, `ETag`), and minor DNS TTL shifts (`<= 60s` when remaining `>= 300s`). Modified JS bundles emit `modified_js_content` (`content_changes_count`) cleanly alongside web page `changed_content_hash`.
