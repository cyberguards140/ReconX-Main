# ReconX Stage 40 — Deduplication & Conflict Management Report

**Source:** [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/correlator.py) (`_deduplicate`, `correlate`), [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/models.py) (`ConflictKind`)

---

## 1. Provider-Preserving Deduplication
- `_deduplicate(results)` deduplicates identical observations **per `(provider_id, query_type, normalized_entity)` tuple**, merging supplementary attributes cleanly rather than collapsing distinct providers together. Each contributing provider retains its own attributable observation, API version, and confidence semantics.

## 2. Conflict & Disagreement Preservation (`ConflictKind`)
All **8** conflict classes are preserved explicitly in `ext_intel_conflicts` rather than silently overwriting earlier values:
1. `LOCAL_VS_PROVIDER_DISAGREEMENT` — Native ReconX Stage 14/15 ASNs differ from external provider ASN claims.
2. `OWNERSHIP_DISAGREEMENT` — Multiple external providers report different ASNs for the same IP (`ipinfo` vs `ripestat`).
3. `PROVIDER_DISAGREEMENT` — Conflicting factual attributes across providers.
4. `VERSION_DISAGREEMENT` — Stage 38 detected version differs from external indexed banner version (`nginx 1.24.0` vs `1.25.3`) or two external providers index different versions.
5. `CONFIDENCE_DISAGREEMENT` — Conflicting flagged vs clean reputation verdicts across reputation sources (`virustotal` vs `alienvault_otx`).
6. `TIMESTAMP_DISAGREEMENT` — Multi-provider observations separated in `observed_at` timestamps.
7. `STALE_PROVIDER_DATA` — Expired cached response retained due to outage (`stale_result_policy="flag_and_retain"`).
8. `INCOMPLETE_PROVIDER_RESPONSE` — Partial or truncated provider payload surfaced transparently.
