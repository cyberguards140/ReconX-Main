# ReconX Stage 40 — Historical URL Intelligence Providers Report

**Primary Category:** `ProviderCategory.URL_HISTORICAL` (`url_historical`)  
**Source:** [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py#L230-L403) (`urlscan`, `wayback`, `commoncrawl`)

---

## 1. Integrated Providers (Reusing Stage 27 Archive Sources)
1. **`wayback`** (`WaybackBridgeAdapter`, *Existing Reuse*): Reuses ReconX's Stage 27 Internet Archive CDX integration (`web.archive.org/cdx/search/cdx`), skipping CSV header row and normalizing archived URLs, HTTP status, MIME types, and `observed_at` timestamps.
2. **`commoncrawl`** (`CommonCrawlBridgeAdapter`, *Existing Reuse*): Bridges `index.commoncrawl.org` CDX JSONL responses cleanly for `QueryType.URL_HISTORY`.
3. **`urlscan`** (`UrlscanBridgeAdapter`, *Existing Reuse*): Defaults to **read-only search** (`https://urlscan.io/api/v1/search/?q=domain:{d}`) without authentication; active URL scan submission (`POST https://urlscan.io/api/v1/scan/` via `QueryType.URL_SCAN_SUBMIT`) is **blocked by default** unless operator explicitly sets BOTH `enable_public_submissions=True`, `public_submission_confirmed=True`, and `enable_external_disclosure=True`.
4. **Secondary Historical URL Coverage:** `alienvault_otx` (`url_list`) provides passive historical URLs alongside community reputation metadata.

## 2. Verification & Limitations
- All 3 primary historical URL adapters passed mock contract verification; `urlscan` public scan gating passed explicit deny-without-confirm and allow-with-confirm tests in `test_stage40_privacy_scope_and_public_submission_gating`.
