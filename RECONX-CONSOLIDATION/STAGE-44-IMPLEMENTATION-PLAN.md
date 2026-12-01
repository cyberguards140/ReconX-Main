# STAGE 44 — Implementation Plan, Staged Roadmap & Minimal First Release Scope

## 1. Architectural Strategy

Stage 44 introduces ReconX's **Cross-Source Intelligence Correlation & Unified Relationship Analysis Engine** in [src/reconx/core/correlation/](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/__init__.py) backed by Alembic migration [p400_35](file:///data/home/Downloads/ReconX/migrations/versions/p400_35_stage44_cross_source_correlation.py) (`down_revision = "p400_34"`). Rather than duplicating Stage 43 canonical identity resolution or replacing Stage 22 topology/Stage 7 attack-surface graphs, Stage 44 consumes canonical identities and cross-stage observations to build an explainable, source-independent, conflict-preserving, time-aware relationship graph.

---

## 2. Minimal First Release Scope (Release 1 / MVP Definition)

To guarantee an actionable, zero-regression foundation before deeper UX/analytics extensions, the **Minimal First Release Scope (MVP)** of Stage 44 covers:

1. **Core 5-Concept Correlation Model & Identity Reuse:** Canonical Entity (Stage 43), Immutable Source Observation link, Typed Relationship (`RelationshipRecord`), Rule Definition, and Assessment Breakdown — backed by `corr_relationships`, `corr_relationship_evidence`, `corr_relationship_assessments`, and `corr_rules`.
2. **Core Taxonomy & Essential Cross-Source Rules:**
   - Domain/DNS hierarchy & resolution (`DOMAIN_HAS_SUBDOMAIN`, `HOSTNAME_RESOLVES_TO_IP`, `HOSTNAME_ALIASES_CNAME`, `DOMAIN_USES_NAMESERVER`, `DOMAIN_USES_MAIL_EXCHANGER`, `HOSTNAME_SHARES_IP` with strict non-ownership guard).
   - Network IP/ASN/CIDR & Service links.
   - Web/JS/API/Tech core links (without executing referenced endpoints).
   - CDN/WAF vs origin protection (`forbid_auto_ownership_inference` & `block_cdn_origin_inference`).
3. **Explainable Confidence & Source Independence:** Upstream origin clustering so same-tool repeats and republished datasets never inflate source count.
4. **Conflict Preservation & Safe Non-Destructive History:** Preserving divergent DNS/method/provider observations as open/resolved conflicts while transitioning unseen edges cleanly to `not_observed_latest` instead of deleting them.
5. **Core Operational Access:** Alembic `p400_35`, CLI `reconx correlation`, authenticated FastAPI `/api/v1/correlation`, and Parameter Registry entry `"correlation"`.

---

## 3. Staged Implementation Roadmap

| Phase | Milestone Name | Delivered Capabilities | Verification Gate |
|---|---|---|---|
| **Phase 1 (Release 1 — MVP Core)** | Schema, Taxonomy & Core Correlation | `p400_35` DDL (`14` `corr_*` tables), 67-type Universal Relationship Taxonomy (Families A–H), 5 mandatory locked guards, deterministic edge hashing, `CorrelationRuleRegistry`, `score_relationship` source-independence model. | `p400_35` upgrade/downgrade/upgrade & unit identity tests pass. |
| **Phase 2 (Cross-Source & Safety)** | Multi-Stage Adapters & Conflict Engine | Cross-stage collector across Stage 7 (`assets`, `attack_surface_*`), Stage 25 (`web_*`), Stages 34–37 (`api_*`, `app_comm_*`), Stage 38 (`tech_intel_*`), Stage 39 (`infra_intel_*`), Stage 40/41/42; `ConflictDetectionEngine` distinguishing CDN anycast multi-IP rotation & stale external datasets from real contradictions; per-rule error isolation. | Live-copy DB correlation + conflict & safety guard tests pass. |
| **Phase 3 (Graph, Temporal & Views)** | Stage 22/7 Bridge, Timeline & Search | Bounded BFS graph traversal (`depth<=5`, `nodes<=500`, `edges<=1500`), Stage 22 `TopologyIntelligenceService.correlate_stage22_topology`, Stage 7 `sync_to_stage7_attack_surface` & `search_unified_with_stage44`, `TemporalCorrelationTracker` (10 lifecycle states + snapshot comparison), Application / Infrastructure / Cross-App analytical views, checkpointed incremental/targeted execution. | Stage 7/22 bridge, historical restoration & scale/memory benchmark tests pass. |
| **Phase 4 (Interfaces & Certification)** | Full UI/API/CLI Parity & Audit | `67`-parameter Registry (`46` boolean toggles), Typer CLI (`13` commands), `22` FastAPI handlers (`44` OpenAPI correlation paths + 4 prior correlation paths), Dashboard V2 `#tab-correlation` / `#view-correlation`, secret/CSV/XSS/role/workspace security tests, full regression & `41` Stage 44 certification reports + `STAGE-44-EVIDENCE.json`. | Security, role auth, CLI/API/Dashboard parity & regression suites pass cleanly. |

All 4 phases are implemented cleanly in Stage 44 (while keeping Stage 45 untouched per scope boundary).
