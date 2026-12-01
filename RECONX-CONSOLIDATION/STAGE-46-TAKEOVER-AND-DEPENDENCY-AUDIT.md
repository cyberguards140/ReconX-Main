# STAGE 46 — Takeover & Dependency Audit

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Dependency Verification Matrix

| Subsystem | Verification Status | Findings / Evidence |
|---|---|---|
| Stage 7 Graph & Provenance | **Verified implemented** | `attack_surface_nodes` (1,489 rows / 40 distinct canonical IDs), `attack_surface_edges` (1,085 rows), `attack_surface_evidence_links` (130 rows), `attack_surface_snapshots` (245 rows) |
| Stage 22 Topology Engine | **Verified implemented** | `TopologyIntelligenceService` & `TopologyGraphEngine` (`src/reconx/core/topology/`), CLI `reconx topology`, API `/api/v1/topology` (`topology_relationships` currently 0 rows) |
| Stage 43 Canonical Identity | **Verified implemented** | `dedup_canonical_entities` & `dedup_normalization_rules` (`p400_34`) |
| Stage 44 Cross-Source Correlation | **Verified implemented** | `corr_relationships`, `corr_relationship_evidence`, `corr_conflicts`, 67 relationship types (`p400_35`) |
| Stage 45 Historical Comparison | **Verified implemented** | `15` `hist_*` tables, `hist_snapshots`, `hist_comparisons`, `hist_graph_deltas` (`p400_36`) |
| Stages 14, 17, 24, 30, 32-42 | **Verified implemented** | IP/ASN, TLS certs, HTTP, App structure, JS/API/Schemas/Params, Tech/Infra/External providers, Lifecycle, Tool health (`reconx.db` populated) |
| Dashboard V2 (`#view-graph`) | **Partially implemented (upgraded)** | Contained basic HTML5 canvas calling Stage 7 `/api/v1/intelligence/graph`; lacked Stage 44/45 evidence trails, projections, paths, clustering, saved views, non-color accessibility & export controls |
