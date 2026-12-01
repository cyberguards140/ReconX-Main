# STAGE 41 — Lifecycle Evaluation Engine

**Audit Date:** 2026-11-29  
**Source Modules:** [evaluator.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/evaluator.py) (`469` lines), [service.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/service.py) (`462` lines)

---

## 1. Evaluation Pipeline

`TechLifecycleService.evaluate_target_async()` orchestrates the full lifecycle evaluation workflow:
1. Resolve configuration across 5 execution profiles (`passive_local_only`, `local_plus_endoflife_optin`, `strict_confirmed_versions_only`, `full_ecosystem_refresh_optin`, `dry_run_plan_only`), Universal Parameter Registry defaults, and explicit CLI/API overrides.
2. Ingest technology & infrastructure observations cleanly from Stages 38 (`tech_intel_service`), 39 (`infra_intel_service`), 37 (`app_communication_service`), 20 (`VersionNormalizer` / service banners), and/or explicit detection inputs.
3. Match canonical products in `VendorProductCatalogue` without conflating similar software families.
4. Normalize version strings strictly without fabricating missing components (`LifecycleVersionEngine`).
5. Apply `LifecycleRuleEngine.evaluate_all()` against matched branch policies and dynamic evaluation date (`as_of_date`).
6. Preserve all unknown fields (`unknown_fields`), conflicting observations/dates (`conflicts`), and source provenance links (`provenance`).
7. Create longitudinal `LifecycleSnapshot` & diff against prior target snapshot (`history.py`), optionally project nodes/edges onto Stage 22 `TopologyGraph` (`graph.py`), and persist all 12 `tl_*` tables atomically inside SQLite with `PRAGMA foreign_keys=ON`.

## 2. Mandatory Guardrails Enforced in Engine Logic

All 5 `MANDATORY_LIFECYCLE_GUARDS` are forced `True` inside `resolve_stage41_config()`:
- `never_infer_vulnerability_from_lifecycle` -> forces `advisory_present = False` and `vulnerability_status = "not_assessed_by_lifecycle_stage"`.
- `never_fabricate_version_parts` -> partial `5.4` remains `5.4`.
- `never_infer_eol_from_missing_releases` -> missing/unmatched branches evaluate as `LifecycleStatus.UNKNOWN`, never `END_OF_LIFE`.
- `redact_credentials_and_secrets` -> scrubs secrets in logs, errors, and exports.
- `validate_source_urls_ssrf` -> enforces HTTPS + allowlisted external vendor endpoints.

## 3. Graceful Dry-Run & Cancellation Support

- `dry_run=True` computes full scope/plan/ingestion counts cleanly without dispatching external network requests or fabricating EOL assertions.
- Mid-run cancellation (`cancel_session`) marks session `cancelled=True` / `status="cancelled"` and halts cleanly across checkpoints (`test_stage41_real_measured_scale_and_memory_benchmarks`: `cancel_session_roundtrip` verified in `45.38 ms`).
