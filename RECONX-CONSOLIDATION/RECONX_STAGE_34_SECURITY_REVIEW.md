# ReconX Stage 34 — Security Review & Safety Boundaries

## 1. Pure Reconnaissance Boundary
ReconX Stage 34 is strictly designed for pure technical reconnaissance, asset discovery, and authorized security research. It strictly excludes:
- Vulnerability scanning or exploit matching.
- Active payload fuzzing or injection payloads (SQLi, XSS, SSRF payloads, deserialization gadgets).
- State-changing or destructive HTTP methods (`POST`, `PUT`, `DELETE`, `PATCH`).

## 2. Anti-SSRF Protections
All network requests in the optional reachability validator are guarded by pre-request DNS resolution checks that evaluate the destination IP:
- Loopback addresses (`127.0.0.0/8`, `::1`) are blocked.
- RFC1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) are blocked.
- Cloud metadata endpoints (`169.254.169.254`, `metadata.google.internal`) are blocked.
- Parameterized endpoints containing unresolved template variables (e.g. `{id}`) are never probed.

## 3. Privacy, Credentials & Nonce Safety
- The normalizer automatically redacts sensitive token parameters (`token`, `api_key`, `secret`, `password`, `jwt`) with `[REDACTED]` prior to logging, database storage, and report export.
- Network probes never transmit user credentials, session cookies, or authorization tokens without explicit authorized scope.
- Requests identify themselves with a transparent research User-Agent: `ReconX-Research/3.0 (+https://reconx.local)`.
