# ReconX Stage 40 — Response Normalization Report

**Source:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/models.py) (`ExternalIntelResult`) & [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py)

---

## 1. Canonical Normalized Model (`ExternalIntelResult`)
Every heterogeneous external response (JSON objects, JSON arrays, Wayback CSV headers, CommonCrawl JSONL, HackerTarget comma-separated lines) transforms cleanly into `ExternalIntelResult`:
- **Attribution & Lineage:** `provider_id`, `provider_name`, `api_version`, `transformation_version="4.0.0"`, `query_type`, `query_identifier`, `data_category`.
- **Canonical Identity:** Lowercased hostname / IP / URL / ASN in `normalized_entity` alongside `original_entity_ref` and structured attributes dictionary.
- **Explicit Confidence & Limitations Semantics:** Distinguishes raw provider metrics from meaning via `provider_confidence_raw` + `provider_confidence_semantics` (e.g., `"VirusTotal third-party engine detection breakdown (informational reputation verdict only)"` vs AbuseIPDB `"AbuseIPDB confidence score 0-100"`), preventing invalid numeric averaging across incompatible scales.
- **Freshness & Cache Metadata:** `cache_status` (`miss | hit | stale`), `observed_at`, `retrieved_at`, `expires_at`, plus `is_partial` and `limitations`.

## 2. Verification Summary
- All 23 operational adapters validated non-empty canonical normalization + attributes in `test_stage40_all_23_operational_adapters_section27_contracts`; large 250-record CT log normalization completed in `2748.34 ms`.
