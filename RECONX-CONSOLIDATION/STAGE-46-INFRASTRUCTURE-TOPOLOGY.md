# STAGE 46 — Infrastructure Topology

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Edge vs Origin Boundary

`infrastructure` maps Hostname -> CDN / WAF / Reverse Proxy -> Hosting Provider -> Load Balancer -> TLS Certificate -> Observed IP while automatically emitting a warning banner reminding operators that observed CDN/edge endpoints do not establish origin IP or corporate ownership.
