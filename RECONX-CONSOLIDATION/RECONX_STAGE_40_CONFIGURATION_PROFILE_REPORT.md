# ReconX Stage 40 — Configuration Profile Report

**Source:** [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/catalogue.py) (`STAGE40_PROFILES`)

---

## 1. Six Built-In Profiles & Conservative Defaults
| Profile Name | Default Query Type | Reputation? | Public Submit? | Keyless Only? | Purpose |
|---|---|---|---|---|---|
| `passive_keyless_public` *(Default)* | `domain_info` | `False` | `False` | Yes | Zero-credential public intelligence (crt.sh, Google/Cloudflare DoH, RIPEstat, Wayback, CommonCrawl, RDAP). |
| `standard_free_tier_keys` | `domain_info` | `True` | `False` | No (uses configured keys) | Enables all documented providers whose keys exist while strictly respecting rate limits. |
| `domain_and_dns_enrichment` | `domain_info` | `False` | `False` | Keyless + configured DNS/domain | Subdomains, CT logs, passive DNS history & DoH correlation (skips asset/reputation). |
| `threat_and_reputation_triage` | `reputation` | `True` | `False` | Keyless + configured rep keys | Advisory reputation queries (VT, AbuseIPDB, OTX, URLhaus, ThreatFox) without public submission. |
| `asset_and_ct_deep` | `host_assets` | `False` | `False` | Uses asset/CT keys | Shodan, Censys, Cert Spotter, crt.sh, ipinfo, RIPEstat with pagination ON. |
| `dry_run_audit_only` | `domain_info` | inherits | `False` | N/A (`dry_run=True`) | Computes eligibility, cache hits & quota estimate with strictly ZERO HTTP calls. |

## 2. Verification
- All 6 profiles exposed identically across Python (`STAGE40_PROFILES`), CLI (`reconx external-intel profiles --json-out`), REST (`GET /api/v1/external-intel/profiles`), and Dashboard V2 (`#stage40ProfileSelect`).
