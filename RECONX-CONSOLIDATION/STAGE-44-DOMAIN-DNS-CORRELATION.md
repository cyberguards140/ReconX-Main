# STAGE 44 — Domain & DNS Correlation

Implemented via `rule:dns_subdomain_hierarchy` and `rule:dns_shared_infrastructure` in [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/rules.py):
- Correlates root domains, subdomains, CNAME aliases, NS/MX/TXT/CAA records, CT certificates, and A/AAAA IPv4/IPv6 resolutions.
- Separates IPv4 vs IPv6 resolution buckets in conflict analysis (`dns_ip_resolution` vs `dns_ipv6_resolution`) so dual-stack hosts (e.g. `scanme.nmap.org`) are not misclassified as conflicting.
- Detects shared IP and shared nameserver footprints (`hostname_shares_ip`, `hostname_shares_nameserver`) strictly labeled `ownership_implied = False`.
