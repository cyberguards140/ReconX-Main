# ReconX Stage 39 — Load Balancer Intelligence Report

**Source:** [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/rules.py#L104-L107), [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/ingestion.py#L465-L482)

## 1. Load Balancer & Traffic Distribution Signals
- **Built-in LB Signatures (`3`):**
  - AWS Elastic Load Balancing (`AWSALB`, `AWSALBCORS` affinity cookies + `.elb.amazonaws.com` CNAME rule)
  - Azure Application Gateway (`ApplicationGatewayAffinity`, `ApplicationGatewayAffinityCORS` cookies)
  - F5 BIG-IP LTM (`f5_bigip_ltm` catalogue identity)
- **DNS Multi-IP Distribution:** `InfraEvidenceIngestor` automatically emits `LOAD_BALANCER` (`DNS Multi-IP Distribution`, `dns.distribution.multi_ip`) whenever >1 unique A/AAAA IP address resolves for a domain, and tags `Anycast` in `AsnIpAssociationRecord` when AS/CDN metadata confirms anycast routing.

## 2. Verification & Limitations
- Verified in `test_stage39_dns_cname_loop_and_multi_cdn_waf_separation` (`13.32.10.5` + `13.32.10.6` produced load-balancer classification) and exposed via `reconx infra-intel lbs` and `/api/v1/infra-intel/sessions/{id}/load-balancers`.
- Multi-IP DNS round-robin does not prove stateful L7 load balancing by itself and is weighted moderately (`0.74`).
