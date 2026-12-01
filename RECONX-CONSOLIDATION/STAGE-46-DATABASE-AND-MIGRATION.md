# STAGE 46 — Database & Migration

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Alembic Revision `p400_37` (`6` `viz_*` Tables)

Migration `migrations/versions/p400_37_stage46_graph_visualization_explorer.py` (`down_revision='p400_36'`) creates: `viz_annotations`, `viz_clusters_cache`, `viz_export_jobs`, `viz_projection_prefs`, `viz_query_audits`, `viz_saved_views`. Verified full `upgrade head -> downgrade p400_36 -> upgrade head` lifecycle on DB copy cleanly before upgrading `reconx.db` to `p400_37 (head)`.
