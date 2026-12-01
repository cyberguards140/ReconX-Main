# ReconX Stage 38 — Web Server and Reverse Proxy Intelligence

## 1. Coverage (`13` Built-In Rules: `8` `web_server`, `5` `reverse_proxy`)

- **Web Servers (`TechCategory.WEB_SERVER`)**: Nginx (`ws.nginx.header`, `ws.nginx.body`), OpenResty, Apache HTTP Server (`ws.apache.header`, `ws.apache.body`), Microsoft IIS, Caddy, LiteSpeed, plus Stage 19 `ServiceObservation` banners (`service:ip:port/tcp`).
- **Reverse Proxies (`TechCategory.REVERSE_PROXY`)**: Envoy (`Server: envoy`, `x-envoy-upstream-service-time`), Traefik, HAProxy (`SERVERID` / `HAPROXY_*` cookie names), Varnish Cache (`Via: ... varnish`).

## 2. Anti-Spoofing & Contradiction Handling (`correlator.py`)
- Header-only web server or proxy signals without HTML/body/network-banner corroboration are automatically capped at `confidence <= 0.72` (`TechDetectionState.WEAK_INDICATION`) and emit `ConflictKind.SPOOF_SUSPICION`.
- Conflicting distinct web server candidates on the same application are preserved as separate records with transparent provenance rather than silently overwriting earlier observations.
