# STAGE 46 — Performance & Scalability

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Bounded Safeguards & Large-Graph Benchmarks (`tracemalloc`)

- Enforces hard ceilings: `max_depth <= 5`, `max_nodes <= 500`, `max_edges <= 1,500`, `max_path_depth <= 5`, `max_paths <= 25`, `export_max_records <= 5,000`.
- **600 nodes / 1,200 edges bounded query (`max_nodes=250`, `max_edges=600`):** `604.61 ms`, `11165.0 KB` peak traced memory (`truncated=True`).
- **Bounded path search (`max_depth=4`):** `551.96 ms`, `10316.4 KB`, found `4` traced paths.
- **5-format export (`json`, `csv_edges`, `graphml`, `markdown`, `html`):** `5150.4 ms`, `11797.9 KB`.
