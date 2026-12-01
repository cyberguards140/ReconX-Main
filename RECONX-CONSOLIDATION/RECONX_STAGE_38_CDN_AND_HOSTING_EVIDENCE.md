# ReconX Stage 38 — Conservative CDN and Hosting Evidence Report

## 1. Stage 38 Scope Boundary vs Stage 39

Stage 38 intentionally does **not** implement Stage 39's dedicated multi-probe CDN, WAF, and autonomous-system hosting attribution engine. Instead, CDN/hosting detection is limited strictly to **conservative correlation over already-observed passive evidence**, gated by `tech_intel.enable_cdn_hosting_correlation` (`--detect-cdn / --no-detect-cdn`):

- Reuses Stage 31 `CdnHostingCorrelator.correlate_hosting(...)` on observed asset URLs.
- Reuses Stage 32 `JsAssetInventoryItem.cdn_provider` metadata.
- Matches explicit unambiguous HTTP edge headers (`CF-RAY` -> `Cloudflare`, `X-Amz-Cf-Id` -> `AWS CloudFront`, `X-Fastly-Request-Id` -> `Fastly`, `X-Akamai-Transformed` -> `Akamai`, `X-Vercel-Id` -> `Vercel`, `Server: Netlify` -> `Netlify`).
- Tags correlated CDN/PaaS records under `TechCategory.CDN_HOSTING_EDGE` and `TechScopeLevel.HOSTING_CDN`, projected via Stage 22 `TopologyRelationshipType.HOSTNAME_USES_CDN`.
- TLS certificate issuer strings (`CertificateDossier.active_certificate.issuer_org`) are attributed conservatively under `TLS_CERTIFICATE_METADATA` without claiming upstream origin IP ownership.
