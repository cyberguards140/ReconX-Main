# ReconX Stage 38 — System Architecture

## 1. End-to-End Passive Pipeline

```text
  [Stage 17/19] [Stage 24] [Stages 30-33] [Stages 34-37] [Manual Passive Fixtures]
        \           |            |              /                 /
         v          v            v             v                 v
    +-----------------------------------------------------------------+
    |       StageTechnologyIngestor (`ingestion.py`)                  |
    |  - Reuses Stage 24 technology_fingerprint_engine                |
    |  - Reuses Stage 31 ThirdPartyLibraryIdentifier & CDN Correlator |
    |  - Evaluates 117+ ReDoS-safe compiled rules across O(1) header  |
    |    index, cookies (names only), meta tags, HTML, JS, CSS & URLs |
    +-----------------------------------------------------------------+
                                    |
                                    v (Normalized RawHit stream)
    +-----------------------------------------------------------------+
    |       TechnologyCorrelator (`correlator.py`)                    |
    |  - Source deduplication (`DEDUP_BY_SOURCE_AND_RULE`)            |
    |  - Spoof-suspicion detection & version conflict preservation    |
    |  - Multi-source confidence calibration & TechDetectionState     |
    |  - Non-destructive false-positive override evaluation           |
    +-----------------------------------------------------------------+
          |                 |                     |                |
          v                 v                     v                v
   [SQLite Repository] [Stage 22 Graph]   [SHA-256 History]  [Redacted Exporter]
   11 tech_intel_*     topology_service   Snapshot/Diff      JSON / MD / HTML / CSV
```

## 2. Core Architectural Design Principles
1. **Reuse Without Duplication:** `StageTechnologyIngestor` calls `technology_fingerprint_engine.fingerprint(...)`, `ThirdPartyLibraryIdentifier.identify_libraries(...)`, and `CdnHostingCorrelator.correlate_hosting(...)` rather than reimplementing upstream logic.
2. **Non-Invasive Additive Integration:** Legacy `technology_intelligence` SQLite table and `/api/v1/intelligence/technologies` route remain untouched. Stage 38 uses `tech_intel_*` tables (`p400_29`) and `/api/v1/tech-intel/*` routes.
3. **Single Graph Engine:** `TechnologyGraphAdapter` maps detections, vendors, versions, pages, assets, and evidence strictly onto existing Stage 22 `TopologyRelationshipType` members (`37` unchanged).
4. **Cross-Process Session Persistence:** `TechIntelRepository.load_session()` & `load_snapshot()` enable independent CLI invocations and restarted API processes to query and export persisted runs seamlessly.
