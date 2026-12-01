# ReconX Stage 39 — Reverse Proxy Intelligence Report

**Source:** [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/rules.py#L74-L82), [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/correlator.py#L158-L168)

## 1. Covered Reverse Proxies & Confidence Model
Covers `9` canonical reverse proxies / ingress caches via `10` built-in rules plus Stage 19–20 service/version and Stage 38 reuse:
- Nginx Reverse Proxy, HAProxy (`SERVERID`, `HAPROXY_*`), Envoy Proxy (`X-Envoy-Upstream-Service-Time`, `Server: envoy`), Traefik Proxy, Caddy Proxy, Apache Traffic Server (`Via: ApacheTrafficServer`), Varnish Cache (`Via: varnish`, `X-Varnish`), Squid Proxy (`Via: squid`), OpenResty.
- Assigns `ProxyConfidenceState`: `directly_identified_proxy` (corroborated or non-spoofable header/service), `strong_proxy_indication`, or `generic_proxy_behavior`.

## 2. Verification & Limitations
- Verified in `test_stage39_multi_stage_reuse_and_conservative_origin_edge` where Envoy & Nginx are correlated from HTTP headers, Stage 19 `ServiceObservation`, Stage 20 `ServiceVersionObservation`, and Stage 38 without duplicating Stage 38 records.
- Generic `Server: nginx` banners alone are marked `spoofable=True` and flagged when uncorroborated by Stage 19/20/proxy headers.
