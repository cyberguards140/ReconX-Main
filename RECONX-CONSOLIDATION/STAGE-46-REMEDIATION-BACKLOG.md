# STAGE 46 — Remediation Backlog

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Follow-Up Enhancements

1. Add automated Playwright browser UI test clicking `#tab-graph`, testing edge-segment hit detection, path highlight toggle, and GraphML download in Chromium.
2. Optionally persist high-volume cluster summaries into `viz_clusters_cache` on background scheduling when node counts exceed 5,000.
