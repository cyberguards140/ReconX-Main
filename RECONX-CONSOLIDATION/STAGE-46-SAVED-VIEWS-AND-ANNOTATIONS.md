# STAGE 46 — Saved Views & Annotations

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Operator Views & Separate Non-Evidential Notes

Backed by `viz_saved_views` and `viz_annotations`. Saved views persist view name, projection, layout, viewport zoom/pan, selected/hidden/pinned nodes, and snapshot references (never auto-deleted). Annotations redact secrets cleanly on write and never alter edge evidence or confidence.
