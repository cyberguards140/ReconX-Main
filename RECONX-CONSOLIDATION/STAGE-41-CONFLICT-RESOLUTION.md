# STAGE 41 — Conflict Preservation & Resolution Policy

**Audit Date:** 2026-11-29  
**Source Modules:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/models.py), [evaluator.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/evaluator.py)

---

## 1. Six Conflict Classifications (`ConflictKind`)

1. `version_conflict` — Multiple observations for the same canonical product on the same application report different normalized versions (e.g., `nginx 1.26.2` from Stage 38 vs `nginx 1.26.1` from Stage 20).
2. `lifecycle_date_conflict` — External mirror or imported policy reports a conflicting `eol_effective_date` vs vendor/baseline policy.
3. `status_disagreement` — Upstream feeds disagree on whether a branch is active vs EOL.
4. `vendor_product_ambiguity` — Raw detection string could match ambiguous vendor lineage.
5. `scheme_mismatch` — Observation version scheme does not match expected product scheme.
6. `stale_policy_conflict` — Policy TTL expiry conflicts with strict confidence settings.

## 2. Transparent Preservation Without Silent Overwriting

Verified in `test_stage41_lifecycle_rules_dates_conflicts_and_non_vuln`:
- When `alt_mirror_feed` reports `nginx 1.26` `eol_effective_date = 2027-12-31` while baseline/official reports `2026-04-30`, **and** two different patch versions are observed (`1.26.2` vs `1.26.1`):
  - Both `LifecycleConflictRecord` entries are retained in `tl_conflicts`.
  - Under default `eol_uncertainty_policy = "conservative_unknown"` (`preserve_conflicts = True`), status surfaces explicitly as `LifecycleStatus.CONFLICTING_INFORMATION` and `version_confidence_label = VersionIdentificationConfidence.CONFLICTING_OBSERVATIONS`.
  - Queryable via CLI (`reconx tech-lifecycle conflicts <sid>`) and API (`GET /api/v1/tech-lifecycle/sessions/{sid}/conflicts`).
