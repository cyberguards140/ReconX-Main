# ReconX Stage 40 — Provider Capability Catalogue

**Source:** [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py) & REST endpoint `GET /api/v1/external-intel/providers/capabilities`

---

## 1. Operational Provider Capability Matrix (23 Operational + 5 Reference Profiles)
| Provider ID | Category | Auth | Req Creds | Req Paid Sub | Supported Query Types | Suitability | Reused Existing? |
|---|---|---|---|---|---|---|---|
| `crtsh` | `certificate_transparency` | `none` | No | No | `ct_logs`, `subdomain_enum` | `existing_reuse` | Yes |
| `certspotter` | `certificate_transparency` | `bearer_token` | No (optional) | No | `ct_logs` | `recommended` | No |
| `google_dns` | `dns_intelligence` | `none` | No | No | `dns_live` | `recommended` | No |
| `cloudflare_doh` | `dns_intelligence` | `none` | No | No | `dns_live` | `recommended` | No |
| `securitytrails` | `domain_subdomain` | `header_key` | Yes | No | `domain_info`, `subdomain_enum`, `dns_history` | `recommended` | No |
| `whoisxml` | `domain_subdomain` | `header_key` | Yes | No | `subdomain_enum` | `optional` | No |
| `dnsdumpster` | `domain_subdomain` | `header_key` | Yes | No | `domain_info`, `subdomain_enum` | `optional` | No |
| `hackertarget` | `domain_subdomain` | `none` | No | No | `subdomain_enum` | `optional` | Yes |
| `threatminer` | `domain_subdomain` | `none` | No | No | `subdomain_enum` | `optional` | Yes |
| `rdap_org` | `domain_subdomain` | `none` | No | No | `domain_info`, `ip_lookup` | `existing_reuse` | Yes |
| `ripestat` | `ip_asn` | `none` | No | No | `ip_lookup`, `asn_lookup` | `recommended` | No |
| `ipinfo` | `ip_asn` | `bearer_token` | Yes | No | `ip_lookup`, `asn_lookup` | `recommended` | No |
| `ip2location` | `ip_asn` | `header_key` | Yes | No | `ip_lookup` | `optional` | No |
| `shodan` | `internet_asset` | `query_param` | Yes | Yes (adv search) | `host_assets`, `ip_lookup`, `subdomain_enum`, `tech_lookup` | `requires_credentials` | No |
| `censys` | `internet_asset` | `basic_auth` | Yes | No | `host_assets`, `ip_lookup`, `ct_logs` | `requires_credentials` | No |
| `wayback` | `url_historical` | `none` | No | No | `url_history` | `existing_reuse` | Yes |
| `commoncrawl` | `url_historical` | `none` | No | No | `url_history` | `existing_reuse` | Yes |
| `urlscan` | `url_historical` | `header_key` | No (search) | No | `url_history`, `tech_lookup`, `url_scan_submit` (opt-in) | `existing_reuse` | Yes |
| `virustotal` | `reputation_threat` | `header_key` | Yes | No | `reputation`, `domain_info`, `ip_lookup`, `url_scan_submit` (opt-in) | `requires_credentials` | No |
| `abuseipdb` | `reputation_threat` | `header_key` | Yes | No | `reputation`, `ip_lookup` | `requires_credentials` | No |
| `alienvault_otx` | `reputation_threat` | `header_key` | No (optional) | No | `subdomain_enum`, `url_history`, `reputation`, `domain_info`, `ip_lookup` | `existing_reuse` | Yes |
| `urlhaus` | `reputation_threat` | `header_key` | Yes (`Auth-Key`) | No | `reputation` | `requires_credentials` | No |
| `threatfox` | `reputation_threat` | `header_key` | Yes (`Auth-Key`) | No | `reputation` | `requires_credentials` | No |
| `domaintools` *(ref)* | `domain_subdomain` | `header_key` | Yes | Yes | Reference-only (0 live calls) | `not_suitable` | No |
| `maxmind` *(ref)* | `ip_asn` | `basic_auth` | Yes | Yes | Reference-only (0 live calls) | `optional` | No |
| `bgpview` *(ref)* | `ip_asn` | `none` | No | No | Reference-only (deprecated/unstable) | `not_suitable` | No |
| `zoomeye` *(ref)* | `internet_asset` | `header_key` | Yes | Yes | Reference-only (0 live calls) | `requires_subscription` | No |
| `fofa` *(ref)* | `internet_asset` | `multi_field` | Yes | Yes | Reference-only (0 live calls) | `requires_subscription` | No |

## 2. Limitations
- Reference-only profiles intentionally do not execute outbound HTTP calls (`adapter=None`); operators requiring paid/commercial access extend `BaseExternalProviderAdapter` without altering the planner or schema.
