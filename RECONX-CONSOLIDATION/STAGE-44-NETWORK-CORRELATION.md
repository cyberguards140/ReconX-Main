# STAGE 44 — Network Correlation

Implemented via `rule:net_ip_asn_cidr_service` in [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/rules.py):
- Computes deterministic `ip_belongs_to_cidr` (`epistemic_class = derived`) membership using Python `ipaddress` network inclusion over IPv4 and IPv6 addresses.
- Links `ipv4`/`ipv6` -> `asn` (`ip_belongs_to_asn`, `source_reported`), hosting providers, exposed ports/services (`ip_exposes_observed_service`, `port_runs_service`), service protocols, identified products, and TLS certificates.
- Distinct from administrative ownership claims.
