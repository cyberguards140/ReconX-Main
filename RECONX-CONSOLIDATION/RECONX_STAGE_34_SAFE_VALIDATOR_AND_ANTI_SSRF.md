# ReconX Stage 34 — Safe Read-Only Validator & Anti-SSRF Enforcement

## 1. Safety Architecture
ReconX enforces a strict pure-reconnaissance boundary. The `SafeEndpointValidator` implements active reachability verification with comprehensive safety constraints:

1. **Strictly Optional**: Network validation is disabled by default (`enable_validation=False`). It executes only when explicitly requested by profile or CLI flag (`--validate`).
2. **Safe Read-Only Methods Only**: Probing is strictly restricted to idempotent `GET` and `HEAD` requests. Destructive or state-changing verbs (`POST`, `PUT`, `DELETE`, `PATCH`) are never transmitted.
3. **Parameterized Endpoint Shielding**: Endpoints containing unresolved placeholders (e.g. `/users/{id}`) are automatically marked `ValidationStatus.UNVALIDATED` and skipped to prevent generating invalid or unintended server requests.
4. **Pre-Request DNS Resolution Check**: Hostnames are resolved to IP addresses prior to initiating any socket connection.

## 2. Anti-SSRF Gate Rules
The validator enforces `is_ip_blocked(ip)` which strictly prohibits communication with:
- **Loopback Addresses**: `127.0.0.0/8`, `::1`.
- **RFC1918 Private Ranges**: `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`.
- **Link-Local & Multicast**: `169.254.0.0/16`, `fe80::/10`, `224.0.0.0/4`.
- **Cloud Metadata Services**: `169.254.169.254`, `metadata.google.internal`, `instance-data`.
- **Internal Domain Names**: `.internal`, `.local`.

When an Anti-SSRF violation is detected, the probe is immediately aborted without sending network packets, and the endpoint status is recorded as `ValidationStatus.SCOPE_BLOCKED`.

## 3. Rate Limiting and Concurrency
To avoid causing resource exhaustion or denial-of-service on target servers:
- Probing is throttled via `asyncio.Semaphore` (default concurrency: 5 concurrent requests).
- Configurable per-probe timeout (default: 3.0s).
- Nonce and privacy preservation: no user cookies or credentials are transmitted.
