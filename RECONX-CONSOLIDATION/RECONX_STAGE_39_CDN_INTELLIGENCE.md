# ReconX Stage 39 — CDN Intelligence Report

**Source:** [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/rules.py#L50-L59), [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/correlator.py#L140-L157)

## 1. Multi-Signal CDN Coverage
Stage 39 identifies `10` major CDN providers across `27` HTTP/header/cache rules plus CNAME suffix & CIDR/ASN rules:
- Cloudflare (`CF-Ray`, `CF-Cache-Status`, `Server: cloudflare`, `.cdn.cloudflare.net`, CIDR `104.16.0.0/13`)
- Akamai (`X-Akamai-Transformed`, `AkamaiGHost`, `X-Cache-Key`, `.edgekey.net`/`.edgesuite.net`)
- Fastly (`X-Fastly-Request-ID`, `X-Served-By: cache-*`, `.fastly.net`, CIDR `151.101.0.0/16`)
- Amazon CloudFront (`X-Amz-Cf-Id`, `X-Amz-Cf-Pop`, `Via: CloudFront`, `.cloudfront.net`, CIDR `13.32.0.0/15`)
- Google Cloud CDN, Microsoft Azure Front Door, Imperva CDN, Bunny CDN, KeyCDN, QUIC.cloud

## 2. Critical Design Separation: CDN Presence != WAF Evidence
When a CDN is identified on a domain without independent WAF product or WAF behavioral indicators (`dom not in waf_domains`), Stage 39 explicitly assigns `waf_state = WafDetectionState.CDN_DETECTED_WAF_UNKNOWN` instead of assuming a WAF is active (verified for Amazon CloudFront in `test_stage39_dns_cname_loop_and_multi_cdn_waf_separation`).

## 3. Verification & Limitations
- Verified end-to-end across unit tests, CLI (`reconx infra-intel cdns`), REST (`/api/v1/infra-intel/sessions/{id}/cdns`), and Dashboard V2 `CDNs` tab.
- Single spoofable `Server` header detections are capped in confidence (`<= 0.72`, `WEAK_INDICATION`) and emit `SPOOF_SUSPICION` if uncorroborated.
