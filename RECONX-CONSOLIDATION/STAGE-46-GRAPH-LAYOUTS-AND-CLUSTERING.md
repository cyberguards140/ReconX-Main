# STAGE 46 — Graph Layouts & Clustering

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## 6 Layouts & 8 Cluster Modes

- **Layouts (`compute_layout`):** `force_directed`, `hierarchical`, `radial`, `tree`, `circular`, `layered` — deterministic coordinate hints keeping pinned coordinates intact and never altering factual relationships.
- **Clustering (`cluster_nodes`):** `root_domain`, `cidr_asn`, `host`, `application`, `api_group`, `technology`, `source`, `relationship_type` — visual grouping preserving all underlying canonical node IDs and member counts.
