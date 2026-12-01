# ReconX Stage 39 — Infrastructure Taxonomy Report

**Source:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/models.py#L34-L88)

## 1. Infrastructure Role Taxonomy (`InfraCategory` — 12 Values)
| Category | Purpose | Separation Rationale |
|---|---|---|
| `cdn` | Edge Content Delivery Network | Edge distribution separated from WAF & origin |
| `waf` | Web Application Firewall product | Distinguished from non-WAF CDNs |
| `reverse_proxy` | L7 ingress / proxy / cache software | Separated from upstream CDN/cloud ASNs |
| `hosting_provider` | Bare-metal/VPS hosting operator | Dedicated infrastructure classification |
| `cloud_provider` | Hyperscale IaaS provider | Separated from edge CDN offerings (e.g. AWS vs CloudFront) |
| `managed_platform` | PaaS / edge app hosting | e.g. Vercel, Netlify, Render, Fly.io, GitHub Pages |
| `load_balancer` | Traffic distribution / Anycast / LB | ELB/ALB, App Gateway, BIG-IP LTM, multi-IP DNS |
| `dns_provider` | Authoritative DNS host | Separated from HTTP serving layer (Route 53, Cloudflare DNS) |
| `registrar` | Domain registration authority | Supported taxonomy slot |
| `as_operator` | Autonomous System network operator | Raw ASN/RDAP operator attribution |
| `edge_network` | Generic edge distribution layer | Supported taxonomy slot |
| `unknown` | Insufficient evidence fallback | Preserves unknowns without guessing |

## 2. Specialized Posture State Machines
- **`WafDetectionState` (8):** `explicitly_identified_product`, `strong_waf_provider`, `waf_behavior_observed`, `suspected_waf_presence`, `cdn_detected_waf_unknown`, `no_waf_evidence`, `conflicting_evidence`, `insufficient_evidence`.
- **`ProxyConfidenceState` (5):** `directly_identified_proxy`, `strong_proxy_indication`, `generic_proxy_behavior`, `unknown_proxy`, `conflicting_evidence`.
- **`OriginEdgeState` (7):** `edge_strongly_indicated`, `hosting_indicated`, `origin_explicitly_known`, `origin_suspected`, `origin_unknown`, `shared_infrastructure`, `conflicting_evidence`.

## 3. Limitations & Remediation
- `registrar` and `edge_network` exist in the canonical `InfraCategory` taxonomy for extensibility, while built-in rule coverage currently focuses on CDN, WAF, reverse proxy, cloud, hosting, managed platform, load balancer, and DNS provider categories (verified by unit tests). Future WHOIS/registrar stages can emit `registrar` records directly.
