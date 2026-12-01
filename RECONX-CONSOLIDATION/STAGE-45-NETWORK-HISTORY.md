# STAGE 45 — Network & Service History

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## IP, Port & Service Lifecycle Tracking

Compares RFC-normalized IPv4/IPv6 tuples, exposed TCP/UDP ports (`new_port_observation`, `port_no_longer_observed`, `network_service_reappeared`), service products/versions, banners, and ASN/CIDR associations while distinguishing `nmap`/`naabu` tool unavailability (`source_unavailable`) from true multi-run service disappearance.
