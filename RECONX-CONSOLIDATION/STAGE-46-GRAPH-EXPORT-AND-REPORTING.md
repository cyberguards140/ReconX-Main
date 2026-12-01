# STAGE 46 — Graph Export & Reporting

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## 5 Secret-Redacted Export Formats

`GraphExporter` exports `json`, `csv_nodes`, `csv_edges`, standards-compliant XML `graphml` (validated via `xml.etree.ElementTree.fromstring`), `markdown`, and XSS-escaped `html` with CSV formula protection, target scope checks, record caps (`<= 5,000`), and `viz_export_jobs` auditing.
