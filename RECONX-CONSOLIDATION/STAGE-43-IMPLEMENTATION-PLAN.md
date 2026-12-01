# STAGE 43 — Implementation Plan & Architecture Blueprint

**Stage:** Stage 43 — Universal Deduplication Engine & Intelligence Record Identity Management  
**Target Migration:** `p400_34` (`down_revision = "p400_33"`, `15` `dedup_*` SQLite tables)  
**Core Package:** `src/reconx/core/deduplication/`

---

## 1. Non-Negotiable Architecture Principles

1. **Four Separated Abstractions:** `RawObservation` (immutable) -> `NormalizedRepresentation` (traceable) -> `CanonicalEntity` (stable identity) -> `EntityAssociation` (reversible link + audit history).
2. **Never Destroy Evidence or Distinctions:** Original observations, timestamps, confidences, source IDs, HTTP methods (`GET` != `POST`), non-default ports/schemes, software versions, protocols, and distinct relationship types (`HOSTS` vs `RESOLVES_TO`) remain separated and intact.
3. **Explainable Matching & Safe Candidate Triage:** Exact (`1.0`/`0.95+`) & strong structured matches (`>=0.85`) may associate automatically when configured; similarity candidates **never** auto-merge (`auto_merge_similarity_candidates` defaults to `False`, manual merge requires explicit confirmation & records reversible rollback snapshots).
4. **Extend Before Replacing:** Reuses Stage 7 `Canonicalizer`/`SensitiveDataScrubber`, Stage 9 `DomainNormalizer`, Stage 13 `HostnameNormalizer`, Stage 34 `CanonicalEndpointNormalizer`, Stage 36 query-string secret redaction, Stage 38 `normalize_tech_identity`, Stage 39 `normalize_ip_address`, Stage 41 `LifecycleVersionEngine`, and Stage 42 tool/provider IDs.

---

## 2. Planned Submodules & Surfaces

- **Core (`src/reconx/core/deduplication/`):** `models.py`, `security.py`, `catalogue.py` (`52`-param schema + `5` profiles + `5` mandatory locked guards), `normalizers.py` (all 17 entity-type normalizers versioned v43.1), `matcher.py` (exact, structured, source-aware, content-hash, similarity candidates & conflict detector), `merger.py` (deterministic survivor selection, reversible alias/merge/rollback), `graph_bridge.py` (Stage 22/7 graph node & edge reconciliation preserving relationship types), `search.py` (indexed multi-field lookup by canonical, original, normalized, alias & source record ID), `reconciler.py` (idempotent incremental + checkpointed historical batch reconciliation), `exporter.py`, `persistence.py`, `service.py`, `__init__.py`.
- **Cross-Stage & Host Hooks:** Stage 7 `UnifiedIngestionPipeline` (`pipeline.py`) & `Deduplicator` (`deduplicator.py`) / `IntelligenceQueryService` (`query.py`) bridge, Stage 22 `TopologyIntelligenceService` reconciliation bridge, `ParameterRegistry._ensure_subsystem_schemas()` (`"deduplication"`, `52` params = `38` booleans / `14` non-booleans).
- **Interfaces:** CLI `dedup` (`deduplication`, `identity`) with ~20 subcommands; Authenticated FastAPI `/api/v1/dedup` & `/api/dedup`; Dashboard V2 `#tab-dedup` & `#view-dedup` (`#stage43DedupSection` + `TOOL_PARAMETER_CATALOG['deduplication']`).
- **Verification & Documentation:** Unit, cross-stage, data-integrity, security, benchmark, CLI/API/GUI parity, full regression, plus `39` `STAGE-43-*.md` reports and `STAGE-43-EVIDENCE.json`.
