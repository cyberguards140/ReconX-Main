# STAGE 44 — Technology & Infrastructure Correlation

Implemented via `rule:tech_product_vendor_lifecycle` & `rule:infra_cdn_waf_proxy_hosting` in [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/rules.py):
- Connects applications -> technologies -> products -> vendors -> detected versions -> Stage 41 lifecycle status (`version_has_lifecycle_status`, tagged `non_vulnerability_awareness_only = True`).
- Ambiguous single-header technology clues (`single_header_only` / `ambiguous_fingerprint`) are labeled `unverified` and capped at `0.48`.
- Maps Stage 39 `infra_intel_asn_ip` / CDN / WAF / reverse-proxy / hosting facts while `block_cdn_origin_inference` strictly blocks attributing origin hosting providers from CDN edge IPs alone.
