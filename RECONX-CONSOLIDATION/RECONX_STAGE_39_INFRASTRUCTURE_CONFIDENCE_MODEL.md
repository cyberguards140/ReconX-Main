# ReconX Stage 39 — Infrastructure Confidence Model Report

**Source:** [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/correlator.py#L88-L139)

## 1. Anti-Inflation Scoring & Confidence Bands
- **Deduplication (`dedup_by_source_and_rule`):** Repeated observations of the same `(evidence_source, rule_id, source_location)` are collapsed so repeated requests or duplicate crawl rows never inflate confidence.
- **Weighted Base + Multi-Source Diversity Bonus:**
  `conf = min(0.99, max_rule_weight_factor + min(0.14, max(0, unique_sources - 1) * 0.05))`
  where `unique_sources` counts distinct `(source_stage, evidence_source)` pairs (e.g. `stage12:dns_cname` + `stage15:ip_dataset_cidr` + `stage24:http_header`).
- **Spoofable Cap:** Signals backed solely by a single spoofable HTTP header (`all_spoofable == True`) are capped at `0.72` and assigned `InfraConfidenceBand.WEAK_INDICATION`.
- **Bands (`InfraConfidenceBand`):** `confirmed_multi_source` (>=2 sources & >=0.85), `strongly_supported` (>=2 sources or >=0.82), `probable`, `weak_indication`, `conflicting`, `rejected_false_positive`, `ambiguous`, `historical_only`, `insufficient_evidence`.
- **Strict Mode (`multi_source_required_high_conf`):** Drops weak single-source detections below `0.70` cleanly.

## 2. Verification & Limitations
- Verified mathematically in `test_stage39_multi_stage_reuse_and_conservative_origin_edge` (`cloudflare_cdn` promoted to `CONFIRMED_MULTI_SOURCE` across >=3 distinct upstream sources) and `test_stage39_parameter_schema_profiles_tristate_and_mandatory_guards`.
- Numerical weights (`0.78–0.92` channel multipliers) reflect expert heuristic calibration rather than statistical dataset fitting.
