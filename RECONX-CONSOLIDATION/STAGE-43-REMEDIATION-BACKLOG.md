# STAGE 43 — Remediation & Follow-On Backlog

1. **Wire Default Runtime `dedup_service` into FastAPI Upload/Scan Workers When Production Scanning Runs:**
   - `UnifiedIngestionPipeline(session, dedup_service_override=...)` cleanly bridges Stage 7 -> Stage 43 when injected; bind `dedup_service` by default in non-`:memory:` async worker factories so every production scan automatically populates canonical dedup records in real time.
2. **Additional Stage Table Collectors in `_collect_cross_stage_records`:**
   - Extend `_collect_cross_stage_records()` progressively to cover optional secondary tables (`infra_intel_asn_ip`, `api_param_records`, `http_observations`, `crawl_forms`) as scan volumes expand.
3. **Playwright / Headless Browser E2E Verification:**
   - Add automated Playwright tests exercising `#tab-dedup`, `Dry-Run Preview`, candidate merge confirmation modal, and rollback actions against live FastAPI `/api/v1/dedup`.
4. **Domain Normalizer `tldextract` Deprecation Cleanup (Upstream Existing File):**
   - Update `src/reconx/core/domain/normalizer.py:124` (`ext.registered_domain` -> `ext.top_domain_under_public_suffix`) in a future domain maintenance pass to silence `tldextract` deprecation warnings.
5. **Proceed to Stage 44 Only When Explicit Authorization Is Issued:**
   - Stage 43 stands certified at Alembic `p400_34 (head)` without touching Stage 44.
