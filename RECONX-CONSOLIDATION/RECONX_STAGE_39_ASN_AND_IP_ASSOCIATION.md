# ReconX Stage 39 — ASN & IP Association Report

**Source:** [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/ingestion.py#L232-L353)

## 1. IPv4 / IPv6 Normalization & Operator Attribution
- `normalize_ip_address` normalizes both IPv4 and IPv6 addresses, tagging RFC scope (`PUBLIC`, `PRIVATE`, `LOOPBACK`, `LINK_LOCAL`, `MULTICAST`, `RESERVED`) into `AsnIpAssociationRecord`.
- For public IPs (`enable_cloud_dataset_matching=True`), `cloud_dataset_manager.match_ip(cip)` (Stage 15 longest-prefix CIDR dataset) enriches provider (`cloudflare`, `aws`, `fastly`, `gcp`, `azure`, `digitalocean`, `github_pages`) and service tag (`CLOUDFRONT`, `CDN_EDGE`, etc.).
- Bug discovered & fixed during Stage 39 testing: AWS `CLOUDFRONT` dataset matches previously fell through `"CDN" in ds_service` into `HOSTING_INDICATED` (`aws`), AND synthetic `RDAPNetworkInfo` required `handle`, `start_address`, and `end_address` fields; both fixed and verified in `ingestion.py`.
- Reuses Stage 14 `NetworkOrganizationResolver` (`provider_resolver.resolve_provider`) cleanly for ASN/RDAP operator classification without inventing unverified ownership claims.

## 2. Verification & Limitations
- Verified in `test_stage39_multi_stage_reuse_and_conservative_origin_edge` (`104.16.132.229` AS13335 Cloudflare edge vs `203.0.113.50` AS24940 Hetzner known origin) and `test_stage39_redaction_xss_csv_traversal_and_fk_cascade` (malformed IP `'invalid-ip!!'` skipped gracefully).
- Passive offline mode relies on local Stage 15 CIDRs and provided/cached Stage 14 dossiers; does not query external paid BGP/WHOIS APIs (Stage 40 boundary).
