# ReconX Stage 40 — Certificate Transparency Providers Report

**Primary Category:** `ProviderCategory.CERTIFICATE_TRANSPARENCY` (`certificate_transparency`)  
**Source:** [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py#L60-L124) (`crtsh`, `certspotter`) & [adapters.py#L1096](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py#L1096) (`censys`)

---

## 1. Integrated Providers
1. **`crtsh`** (`CrtshAdapter`, *Existing Reuse*): Reuses ReconX's existing Stage 10/17 CT integration (`reconx.core.certificates.ct.CertificateTransparencyEngine`), normalizing wildcard and SAN newline entries into distinct `ExternalIntelResult` records with `issuer_name` and `not_after` (`default_rpm_limit=12`, `default_cache_ttl_seconds=86400`).
2. **`certspotter`** (`CertSpotterAdapter`, *Recommended*): Uses SSLMate Cert Spotter v1 endpoint (`https://api.certspotter.com/v1/issuances?domain={domain}&expand=dns_names`) with optional Bearer token for higher quota limits (`env: CERTSPOTTER_API_KEY`).
3. **`censys`** *(Cross-category CT + Host Assets)*: Supports `QueryType.CT_LOGS` via Basic Auth against Censys v2 when credentials are stored.

## 2. Verification & Scale Evidence
- Tested cleanly across mock contract suite (`crtsh` + `certspotter`) AND large-volume `250`-certificate normalization benchmark (`2748.34 ms`, `2406.4 KB` peak memory), corroborating Stage 17 CT certificates and projecting `TopologyRelationshipType.DOMAIN_USES_CERTIFICATE` edges onto Stage 22 Graph with `EvidenceProvenanceType.SOURCE_REPORTED`.
- **Limitations:** `crt.sh` community PostgreSQL endpoints experience transient HTTP `502`/`504` under heavy wildcard load; handled via long 24h TTL cache + stale-on-failure retention.
