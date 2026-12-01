# STAGE 41 — Stage 38 & Stage 37 Integration

**Audit Date:** 2026-11-29  
**Source Modules:** [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/ingestion.py) (`263` lines), [graph.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/graph.py) (`101` lines)

---

## 1. Stage 38 Technology Inventory Ingestion (`ingest_stage38_detections`)

Stage 41 reads `TechIntelSession` records from `tech_intel_service` (`Stage 38`), extracting:
- `canonical_name`, `category` mapped safely to the 18-category `TechLifecycleCategory` taxonomy (`_STAGE38_TO_STAGE41_CAT`)
- `version_summary` & `version_candidates` precision (`VersionPrecision.EXPLICIT_DISCLOSED` -> high initial identification confidence; inferred fingerprints -> `inferred_fingerprint`)
- `confidence` filtered by `min_confidence_threshold`, ignoring records where `is_false_positive=True`
- `asset_associations` & `evidence_records[0].source_location` for provenance continuity

## 2. Stage 37 Frontend ↔ Backend Relationship Context (`ingest_stage37_app_comm`)

When `ingest_stage37_app_comm=True` and `stage37_session_id` is supplied (as verified across frontend JS asset & backend API mappings), Stage 41 enriches `VersionObservationRecord.frontend_asset` and `backend_service`, projecting `FRONTEND_ASSET` nodes onto Stage 22 topology (`LifecycleGraphAdapter`).

## 3. Verified Cross-Stage Pipeline Test

Verified in `test_stage41_stage38_39_20_integration_and_graph`:
- Live `TechIntelService` evaluated `HttpResponseObservation` (`Server: nginx/1.24.0`, `X-Powered-By: PHP/8.2.15`) -> ingested directly into Stage 41 together with Stage 20 `ServiceVersionObservation` (`OpenSSH 8.9p1 Ubuntu-3ubuntu0.10`), producing lifecycle evaluations and >=4 Stage 22 topology graph nodes.
