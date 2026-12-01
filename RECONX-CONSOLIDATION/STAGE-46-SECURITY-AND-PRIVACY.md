# STAGE 46 — Security & Privacy

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Passive Read-Only Exploration & Defensive Controls

- Authentication (`get_current_user`) + RBAC (`require_operator` on mutations).
- Strict workspace & target scope isolation (`verify_scope_isolation`).
- Strict ID format checks rejecting `..`, `;`, newlines & control chars (`validate_graph_id`).
- Secret redaction across node labels, annotations, explanations, JSON, CSV, GraphML XML, Markdown & HTML.
- HTML `<script>` escaping, CSV formula prefixing (`'=cmd`), export destination guard (`validate_safe_export_path`), zero target network requests triggered by visualization, and `viz_query_audits` logging.
