# ReconX Stage 39 — Origin Versus Edge Classification Report

**Source:** [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/correlator.py#L169-L211), [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/ingestion.py#L258-L271)

## 1. Conservative Origin-vs-Edge Boundary Rules
Stage 39 uses `OriginEdgeState` (`edge_strongly_indicated`, `hosting_indicated`, `origin_explicitly_known`, `origin_suspected`, `origin_unknown`, `shared_infrastructure`, `conflicting_evidence`):
- Edge CDNs (`cloudflare`, `fastly`, `akamai`, `amazon_cloudfront`, `azure_frontdoor`, `imperva`) map to `edge_strongly_indicated` and NEVER falsely imply origin disclosure.
- Hosting/IaaS ASNs (`hetzner`, `digitalocean`, `ovhcloud`, `vultr`, `aws` non-CloudFront, `gcp`, `azure` non-FrontDoor) map cautiously to `hosting_indicated`.
- `origin_explicitly_known` is ONLY assigned when an IP matches operator-supplied `known_origin_ips` or an explicit analyst override (`OverrideAction.MARK_ORIGIN_CONFIRMED`).
- Simultaneous edge and hosting evidence on the same domain sets `origin_edge_state = conflicting_evidence` and emits `ConflictKind.ORIGIN_EDGE_AMBIGUITY`.

## 2. Verification & Limitations
- Verified across Cloudflare edge vs Hetzner known origin in `test_stage39_multi_stage_reuse_and_conservative_origin_edge`, CloudFront edge CIDR `13.32.10.5` fix in `test_stage39_dns_cname_loop_and_multi_cdn_waf_separation`, and API `mark_origin_confirmed` override in `test_stage39_cli_authenticated_api_and_dashboard_v2`.
- Never attempts historical certificate IP leaks, origin IP bruteforcing, or unverified bypass probing.
