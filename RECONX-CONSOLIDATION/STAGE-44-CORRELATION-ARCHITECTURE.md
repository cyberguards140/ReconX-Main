# STAGE 44 — Correlation Engine Architecture

## 1. Five First-Class Concepts

Stage 44 strictly separates five architectural primitives inside [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/models.py):
1. **Canonical Entity** — Managed exclusively by Stage 43 (`dedup_canonical_entities`), referenced via deterministic canonical IDs without introducing a competing entity store.
2. **Observation (`CorrelationFactInput` / `RelationshipEvidenceItem`)** — Immutable source report/measurement attributed to stage, tool, provider, upstream lineage origin, timestamp, and checksum/reference.
3. **Relationship (`RelationshipRecord`)** — Directed, bidirectional, or undirected typed edge uniquely keyed by `(workspace_id, source_canonical_id, target_canonical_id, relationship_type, direction, context_key)`.
4. **Correlation Rule (`CorrelationRuleDefinition`)** — Versioned, modular evaluator declaring allowed source/target types, required fields, exclusion guards, time window, and cost.
5. **Correlation Assessment (`RelationshipAssessmentRecord` & `HistoricalStateRecord`)** — Explainable confidence math breakdown, epistemic classification, contradiction list, and temporal transition log.

## 2. Deterministic Traceable Pipeline

```
Canonical Entities (Stage 43) -> Cross-Stage Observations (Stages 7, 22, 24-42)
  -> CorrelationRuleRegistry (13 categories, per-rule error isolation)
  -> CandidateRelationship -> ConflictDetectionEngine
  -> ConfidenceAndIndependenceEngine (upstream lineage clustering + factor math)
  -> CorrelationRepository (14 SQLite FK-safe corr_* tables)
  -> Stage 22/7 Graph Sync & Bounded BFS + Application/Infrastructure/Cross-App Views
  -> TemporalCorrelationTracker & Graph Snapshot Diffs
```

## 3. Epistemic Discipline Guarantee

Every persisted edge stores an explicit `epistemic_class`:
- `directly_observed` — Live DNS, HTTP, port/service, JS/DOM or probe observation.
- `source_reported` — Third-party provider, vendor catalog, or external passive feed record.
- `derived` — Deterministic structural computation (e.g. IP within CIDR prefix, FQDN child of root domain, schema operation mapping).
- `inferred` / `probable` / `hypothetical` — Multi-fact structural or shared-infrastructure inference, capped appropriately and opt-in for hypothetical candidates.
- `conflicting` / `unverified` — Divergence detected across sources or ambiguous single-header evidence.

Inferred or shared-infrastructure links are never promoted automatically to `directly_observed` and never assert common administrative ownership.
