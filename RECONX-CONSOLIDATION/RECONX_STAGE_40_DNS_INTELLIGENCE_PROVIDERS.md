# ReconX Stage 40 — DNS Intelligence Providers Report

**Primary & Secondary Category:** `ProviderCategory.DNS_INTELLIGENCE` (`dns_intelligence`)  
**Source:** [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py#L547-L633)

---

## 1. Integrated DNS Intelligence Providers
1. **`google_dns`** (`GoogleDnsAdapter`, *Recommended*): Queries Google Public DNS DoH JSON API (`https://dns.google/resolve?name={domain}&type=A`) for `QueryType.DNS_LIVE`. Unauthenticated, high availability, normalizes `Answer` RR type/TTL/data cleanly.
2. **`cloudflare_doh`** (`CloudflareDohAdapter`, *Recommended*): Queries Cloudflare 1.1.1.1 DoH JSON (`https://cloudflare-dns.com/dns-query?name={domain}&type=A` with `Accept: application/dns-json`) for `QueryType.DNS_LIVE`.
3. **Secondary Passive DNS History Providers:** `securitytrails` (`dns_history`), `whoisxml`, `dnsdumpster` provide passive historical/auxiliary DNS mappings.

## 2. Correlation Against Native Stages 9–13 & Limits
- External DoH answers and passive DNS records are correlated in [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/correlator.py#L107-L121) as `correlation_domain="dns"` / `native_stage="stage9_13"` (`corroborated` vs `enriched_new`), NEVER overwriting native Stage 13 DNS resolution records.
- **Verification:** `google_dns` and `cloudflare_doh` passed single-provider (`42.03 ms` benchmark), cache hit (`16.59 ms`), timeout isolation (`16.19 ms`), HTTP `429` partial isolation, and 3-failure circuit breaker open tests in [test_stage40_external_intel.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage40_external_intel.py) & [test_stage40_security_and_scale.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage40_security_and_scale.py).
