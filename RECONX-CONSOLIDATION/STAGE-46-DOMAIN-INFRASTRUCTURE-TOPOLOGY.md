# STAGE 46 — Domain-to-Infrastructure Topology

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Projection Behavior

`domain_infrastructure` projects Root Domain -> Subdomain -> Hostname -> DNS Record / Nameserver / MX -> IP -> ASN / CIDR / Service / Certificate / CDN/Hosting edges, verified against seeded DNS/ASN/RDAP/CDN graphs in unit tests.
