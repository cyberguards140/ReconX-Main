# STAGE 42 — Tool Capability Availability Intelligence

**Implementation:** [compatibility.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/compatibility.py) (`CapabilityMatrixBuilder`)

---

## 1. Separating What a Tool Supports from What ReconX Can Execute

A core Stage 42 design goal is preventing confusion between an upstream tool's documented features and what is actually executable right now inside ReconX. Every `CapabilityStateRecord` in `th_capability_states` tracks six explicit orthogonal booleans:

| Column / Flag | Semantic Meaning |
|---|---|
| `tool_supports` | Upstream binary or provider natively supports this reconnaissance capability |
| `adapter_implements` | ReconX Stage 4/6/23/40 adapter exposes and serializes this capability |
| `registered` | Tool & capability are registered cleanly in Stage 4 / Stage 42 inventory |
| `configured` | Required settings, paths, or credentials exist locally |
| `tested` | Adapter mapping has been exercised cleanly under the current configuration |
| `currently_executable` | True **only** when non-retired, installed/available, identity-verified, compatible, and adapter-implemented |

---

## 2. Capability Categories Mapped Across Ecosystem

- **Recon Binary Outputs & Modes:** `subdomain_enumeration`, `dns_resolution`, `http_probes`, `port_scan`, `service_detection`, `tls_certificate_audit`, `content_discovery`, `url_crawling`, `historical_urls`, `js_analysis`.
- **Stage 23 Network Builtins:** `network_fallback`, `tls_handshake_probe`, `service_fingerprint`.
- **Stage 40 External Providers:** Per-provider `QueryType` capabilities (`domain_intel`, `ip_lookup`, `dns_records`, `cert_search`, `tech_lookup`, `asn_lookup`), with `currently_executable = False` cleanly indicated when `auth_required`!
