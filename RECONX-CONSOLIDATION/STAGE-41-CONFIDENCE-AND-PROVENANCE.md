# STAGE 41 — Confidence Levels & Source Provenance

**Audit Date:** 2026-11-29  
**Source Modules:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/models.py), [evaluator.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/evaluator.py)

---

## 1. Three Orthogonal Confidence Axes

Stage 41 refuses to collapse detection reliability, version specificity, and lifecycle date reliability into a single opaque score:

1. **Technology Detection Confidence (`tech_detection_confidence` — float `0.0–1.0`):** Preserved directly from Stage 38/39/20 observation evidence.
2. **Version Identification Confidence (`version_identification_confidence` + `VersionIdentificationConfidence` — 8 Labels):**
   - `exact_confirmed_direct`
   - `exact_provider_reported`
   - `inferred_fingerprint`
   - `version_range`
   - `major_only`
   - `technology_only_version_unknown`
   - `conflicting_observations`
   - `unverified`
3. **Lifecycle Data & Date Confidence (`lifecycle_data_confidence` + `DateConfidenceLevel` — 5 Levels):**
   - `officially_announced` (`0.95` base)
   - `independently_corroborated` (`0.92` base)
   - `provider_reported` (`0.82` base)
   - `estimated` (`0.45` base)
   - `unknown` (`0.15` base)
   *(Penalized explicitly by `-0.15` when `freshness_state == "stale"` and `-0.25` when `has_conflict == True`.)*

## 2. Traceable Source Provenance (`tl_source_provenance`)

Every evaluation emits `SourceProvenanceRecord` entries persisted to SQLite (`tl_source_provenance`) and queryable via CLI (`reconx tech-lifecycle provenance <session_id>`) and API (`GET /api/v1/tech-lifecycle/sessions/{session_id}/provenance`), recording `source_type`, `source_name`, `source_url`, `external_provider_id`, `confidence_level`, `date_confidence`, `raw_excerpt`, and `fetched_at`.
