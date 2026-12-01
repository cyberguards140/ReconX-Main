# ReconX Stage 40 — IP & ASN Intelligence Providers Report

**Primary Category:** `ProviderCategory.IP_ASN` (`ip_asn`)  
**Source:** [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py#L634-L788) & [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/correlator.py#L124-L159)

---

## 1. Evaluated & Integrated Providers
1. **`ripestat`** (`RipestatAdapter`, *Recommended*): Unauthenticated community endpoint (`https://stat.ripe.net/data/network-info/data.json?resource={target}`) supporting both `ip_lookup` and `asn_lookup` (`sourceapp=reconx`). Normalizes ASNs, holder strings, and announced CIDR prefixes.
2. **`ipinfo`** (`IpinfoAdapter`, *Recommended*): Bearer-authenticated endpoint (`https://ipinfo.io/{ip}/json` / `/AS{num}/json`) supporting `ip_lookup` and `asn_lookup` (50,000 requests/month free tier documented; `env: IPINFO_TOKEN`).
3. **`ip2location`** (`Ip2LocationAdapter`, *Optional*): `https://api.ip2location.io/?key=...&ip={ip}` supporting `ip_lookup` (`30,000` calls/mo free key documented).
4. **Bridged Cross-Category Sources:** `rdap_org` (`ip_lookup`), `censys`, `shodan`, `abuseipdb`, `virustotal`.
5. **Non-Default Reference Profiles:**
   - `maxmind` *(Optional reference)*: Offline database license download model (`GeoLite2`); does not query per-IP REST by default.
   - `bgpview` *(Not Suitable)*: Marked `ProviderSuitability.NOT_SUITABLE` due to documented upstream instability / deprecation.

## 2. ASN Ownership Conflict Verification
- Verified in `test_stage40_cross_stage_correlation_conflicts_history_and_stage22_graph` (`PASSED`): when `ipinfo` reported `AS15133`, `ripestat` reported `AS99999`, and native Stage 14/15 context held `AS13335`, [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/correlator.py) emitted BOTH `ConflictKind.OWNERSHIP_DISAGREEMENT` and `ConflictKind.LOCAL_VS_PROVIDER_DISAGREEMENT` while keeping Stage 14/15 records authoritative.
