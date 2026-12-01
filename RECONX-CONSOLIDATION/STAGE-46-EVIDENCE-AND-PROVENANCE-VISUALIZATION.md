# STAGE 46 — Evidence & Provenance Visualization

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## 10 Edge Evidence States & Accessible Visual Encoding

Supported states: `directly_observed`, `source_reported`, `derived`, `inferred`, `probable`, `hypothetical`, `conflicting`, `unverified`, `no_longer_observed`, `superseded`.

`classify_edge_visuals()` pairs every edge with non-color cues: `solid` (`[DIRECT]`, `[REPORTED]`), `dashed` (`[DERIVED]`, `[SUPERSEDED]`), `dotted` (`[INFERRED]`, `[PROBABLE]`, `[UNOBSERVED]`, `[UNVERIFIED]`), and `double_wave` (`[CONFLICT!]`). Clicking an edge queries `inspect_edge()` and displays supporting & conflicting evidence trails.
