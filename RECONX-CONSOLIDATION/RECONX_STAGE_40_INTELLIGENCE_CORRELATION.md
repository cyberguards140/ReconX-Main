# ReconX Stage 40 — Cross-Stage Intelligence Correlation Report

**Source:** [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/correlator.py) (`ExternalIntelCorrelator`)

---

## 1. Stage 9–39 Integration Matrix
| External Category | Native ReconX Stage Target | Correlation Domain | Agreement Logic |
|---|---|---|---|
| Domain / DNS (`domain_subdomain`, `dns_intelligence`) | Stages 9–13 (`native_subdomains`, `native_ips`) | `domain` / `dns` | `corroborated` vs `enriched_new` (`stage9_13`) |
| IP / ASN (`ip_asn`) | Stages 14–15 (`native_asns`, `native_ips`) | `ip_asn` | Matches ASN -> `corroborated`; differs from `native_asns` -> `conflict` (`LOCAL_VS_PROVIDER_DISAGREEMENT`) |
| Certificate Transparency (`certificate_transparency`) | Stages 17, 21 (`native_certs`, `native_subdomains`) | `certificate` | `corroborated` vs `enriched_new` (`stage17_21`) |
| Historical URLs (`url_historical`) | Stages 24–37 (`native_urls`) | `url` | `corroborated` vs `enriched_new` (`stage24_37`) |
| Asset / Tech / Infra (`internet_asset`, `technology_infra`) | Stages 19–20, 38, 39 (`tech_intel_service`, `infra_intel_service`) | `technology` / `infrastructure` | Detects `VERSION_DISAGREEMENT` cleanly against Stage 38 without overwriting |
| Reputation / Threat (`reputation_threat`) | Strictly separate (`advisory_reputation_only`) | `reputation` | Kept strictly separated from vulnerability/compromise verdicts |
| Graph Projection | Stage 22 (`topology_service.store_topology`) | Relationship Graph | `EvidenceProvenanceType.SOURCE_REPORTED` directed edges |

## 2. Verification Summary
- Passed `test_stage40_cross_stage_correlation_conflicts_history_and_stage22_graph`: validated `corroborated`, `enriched_new`, `OWNERSHIP_DISAGREEMENT`, `LOCAL_VS_PROVIDER_DISAGREEMENT`, `CONFIDENCE_DISAGREEMENT`, and Stage 22 graph projection cleanly.
