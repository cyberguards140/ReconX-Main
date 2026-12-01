# ReconX Stage 39 — DNS Infrastructure Intelligence Report

**Source:** [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/ingestion.py#L354-L515)

## 1. Correlated DNS Evidence Types
Stage 39 ingests both Stage 12–13 `DNSDossier` objects (`records_by_type["A"|"AAAA"|"CNAME"|"NS"|"MX"|"TXT"]`, `cname_chain`) and raw DNS JSON arrays (`--dns-json` / API `raw_dns_records`):
- **NS Records (`dns.ns.cloudflare`, `dns.ns.route53`):** Attributes authoritative DNS hosting separately from HTTP edge CDNs.
- **A / AAAA Multi-IP Records:** Classifies `single_endpoint` vs `dns_multi_ip_distribution` vs `edge_cname_distribution`, emitting `LOAD_BALANCER` (`DNS Multi-IP Distribution`) when multiple endpoints serve a single FQDN.
- **TTL Preservation:** Records `min_ttl` cleanly in `DnsCnameChainRecord` for short-TTL fast-failover/edge detection.
- **IP Enrichment Fallback:** When Stage 14 network dossiers are omitted, Stage 39 still runs resolved A/AAAA IPs through Stage 15 `cloud_dataset_manager.match_ip` cleanly.

## 2. Verification & Limitations
- Verified in `test_stage39_dns_cname_loop_and_multi_cdn_waf_separation` and `test_stage39_multi_stage_reuse_and_conservative_origin_edge`.
- Built-in NS provider rules explicitly cover Cloudflare DNS and Route 53; additional NS providers can be added via `rule-import` JSON without code changes.
