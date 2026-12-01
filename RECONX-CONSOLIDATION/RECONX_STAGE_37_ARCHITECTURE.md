# ReconX Stage 37 — Architecture

## 1. Design Philosophy
Stage 37 strictly follows `Discover → Collect → Normalize → Correlate → Understand → Compare → Preserve Evidence → Report` purely over already-collected upstream ReconX intelligence (Stages 24, 30, 31, 32, 33, 34, 35, 36) and optional offline JS/page fixtures.

## 2. Pipeline Data Flow
```
Stages 30/31/32 (Apps, Pages, JS Assets)
      + Stage 33 & Raw JS (API Clients, baseURLs, Call Sites, Dynamic Exprs)
      + Stage 34 (Backend ApiEndpoint & ApiEndpointGroup)
      + Stage 35 (NormalizedOperation & Server Base URLs)
      + Stage 36 (Canonical ParameterRecord Definitions)
      + Stage 24 (HttpResponseObservation Metadata)
                  │
                  ▼
     StageCommunicationIngestor.collect_all()
                  │
                  ▼
   CommunicationRelationshipMatcher.match_all()
     ├─ Origin / IDN / Port Isolation
     ├─ Relative & Client baseURL Resolution
     ├─ Pre-indexed O(1) Path/Template/Method/Spec Alignment
     ├─ Third-Party SaaS / Internal / First-Party Categorization
     ├─ Frontend -> Backend Parameter Flow Linking
     └─ Unmatched Refs & Orphaned Endpoints Audit
                  │
      ┌───────────┼───────────┐
      ▼           ▼           ▼
 Stage 22 Graph  SQLite DB   History Snapshots
 (`topology_service`) (12 `app_comm_*`) (SHA-256 Diffing)
      │           │           │
      └───────────┼───────────┘
                  ▼
      CLI / FastAPI REST / Dashboard V2 / Redacted Exporters
```

## 3. Architectural Non-Duplication Guarantees
1. **Single Topology Graph**: `CommunicationGraphAdapter` projects into Stage 22 `topology_service` without adding a second graph store, custom Cytoscape/Canvas renderer, or modifying `TopologyRelationshipType` (`37` fixed members).
2. **Single UI**: Stage 37 views extend `reconx-dashboard-v2.html` directly inside `#view-fuzzing` (`#stage37CommSection`) and reuse `#tab-graph` (`loadAttackSurfaceGraph()`).
3. **Single Registry**: Stage 37 parameters register under `_subsystem_schemas["app_communication"]` leaving the 23 Stage 5 binary schemas intact.
