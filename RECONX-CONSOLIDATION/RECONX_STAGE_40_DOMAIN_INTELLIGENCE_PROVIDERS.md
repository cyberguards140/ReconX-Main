# ReconX Stage 40 — Domain Intelligence Providers Report

**Primary Category:** `ProviderCategory.DOMAIN_SUBDOMAIN` (`domain_subdomain`)  
**Source:** [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py) & [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/models.py)

---

## 1. Integrated Providers & Reuse Attribution
1. **`rdap_org`** (`RdapOrgBridgeAdapter`, *Existing Reuse*): Bridged cleanly from ReconX Stage 9 registration intelligence (`https://rdap.org/domain/{domain}`, `/ip/{ip}`). No key required; normalizes registrar/status/event dates cleanly (`domain_info`, `ip_lookup`).
2. **`hackertarget`** (`HackerTargetBridgeAdapter`, *Existing Reuse*): Bridged from `reconx.core.subdomains.collectors.passive_dns`. Parses CSV `host,ip` lines for `subdomain_enum` safely (`default_daily_limit=50`).
3. **`threatminer`** (`ThreatMinerBridgeAdapter`, *Existing Reuse*): Bridged from Stage 10 passive DNS (`https://api.threatminer.org/v2/domain.php?q={d}&rt=5`). Normalizes discovered hostnames with `parent_domain` attribution.
4. **`securitytrails`** (`SecurityTrailsAdapter`, *Recommended*): Uses `APIKEY` header against `https://api.securitytrails.com/v1/` for `domain_info`, `subdomain_enum`, and `dns_history`. Free tier typically limited (~50 calls/mo); treated as key-required (`env: SECURITYTRAILS_API_KEY`).
5. **`whoisxml`** (`WhoisXmlAdapter`, *Optional*): Subdomain enumeration via `https://subdomains-api.whoisxmlapi.com/api/v1` (credit cost `4`).
6. **`dnsdumpster`** (`DnsDumpsterAdapter`, *Optional*): Uses `X-API-Key` against `https://api.dnsdumpster.com/domain/{domain}` for `domain_info` and `subdomain_enum`.
7. **`domaintools`** *(Reference Only)*: Explicitly marked `ProviderSuitability.NOT_SUITABLE` (`requires_subscription=True`) due to enterprise contract pricing; skipped safely during planning.

## 2. Verification & Limitations
- All 6 operational domain adapters passed mock contract verification in `test_stage40_all_23_operational_adapters_section27_contracts`. Live commercial quotas (e.g., SecurityTrails free tier monthly credit caps) are tracked conservatively unless headers update `remaining_reported`.
