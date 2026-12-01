# ReconX Stage 40 — Cache & Terms-Compliant Retention Policy Report

**Source:** [cache.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/cache.py) (`ExternalIntelCache`), [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/persistence.py) (`ext_intel_cache`)

---

## 1. Retention Classes & Architecture Separation
ReconX separates **transient raw provider payloads** (`ext_intel_cache`) from **durable normalized native history** (`ext_intel_records`, `ext_intel_correlations`, `ext_intel_snapshots`):
- **`STANDARD_TTL`:** Standard cached response up to TTL (`expires_at`) and maximum retention bound (`purge_after`).
- **`SHORT_VOLATILE`:** Short-lived entries (live DNS / volatile statuses).
- **`TRANSIENT_CACHE_ONLY`:** Eligible for live lookup fallback during short windows without raw excerpt storage.
- **`NO_RAW_RETENTION`:** Never stored in cache or raw excerpt columns (`store()` returns `None` immediately).

## 2. Operational Controls & Verification
- **Cache Hit Before Network:** `cache_hit_repeat` served identical `google_dns` query in **`16.59 ms`** vs `42.03 ms` (miss) with **0** network calls.
- **Force Refresh Bypass:** `force_refresh=True` bypasses valid cache cleanly.
- **Stale-On-Failure Fallback:** Verified `STALE_PROVIDER_DATA` delivery when upstream returns `503` after TTL expiry (within `purge_after`).
- **Selective Invalidation & Purge:** Verified `invalidate_cache(...)` and `purge_cache()` delete expired cache rows while retaining `ext_intel_sessions` / `ext_intel_records` history cleanly (`test_stage40_cache_ttl_stale_fallback_invalidation_and_retention_purge`).
