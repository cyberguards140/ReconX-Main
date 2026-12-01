# ReconX Stage 39 — Application Infrastructure Association Report

**Source:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/models.py#L325-L358), [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/ingestion.py#L810-L852)

## 1. Application -> Domain -> Infrastructure & Stage 38 Reuse
- Every `InfraClassificationRecord` preserves both `domain` and `application` (`https://{domain}` or Stage 38 application origin URI) plus `related_tech_ids`.
- Reuses Stage 38 `TechDetectionRecord` items (`cdn_hosting_edge`, `reverse_proxy`, `web_server` categories via `tech_intel_service`) mapped through `_PROVIDER_ALIAS_NORM` as supporting evidence (`InfraEvidenceSource.STAGE38_TECH_DETECTION`) without creating duplicate Stage 38 DB rows.
- Caught and resolved SQLite mixed naive/aware timestamp sorting issue when scanning recent Stage 38 sessions in `ingestion.py` (`enable_stage38_reuse=True`).

## 2. Verification & Limitations
- Verified in `test_stage39_multi_stage_reuse_and_conservative_origin_edge` (`related_tech_ids` populated from Stage 38 session) and queryable by `--application` (CLI) / `?application=` (REST) / `Application` filter (Dashboard V2).
- Requires prior Stage 38 scan (or explicit `stage38_session_id`) for Stage 38 application-tech reuse; gracefully no-ops when absent.
