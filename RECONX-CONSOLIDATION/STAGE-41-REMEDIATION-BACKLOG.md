# STAGE 41 — Remediation Backlog

**Audit Date:** 2026-11-29  
**Status Summary:** All P0/P1 functional, security, migration, and parity defects discovered during Stage 41 testing have been resolved; items below capture optional future enhancements and residual environmental backlog outside Stage 41 blockers.

---

## 1. Defects Discovered & Remediated During Stage 41 Implementation

| Issue ID | Severity | Location & Description | Resolution Status |
|---|---|---|---|
| `S41-FIX-01` | High | `_RANGE_RE` in `version_engine.py` misclassified distro hyphens (e.g. `Ubuntu-3ubuntu0.10`) as version range expressions. | **Fixed & Verified** — Restricted hyphen range pattern to `\d\s+-\s*\d`. |
| `S41-FIX-02` | Medium | `VersionNormalizer` Stage 20 helper stripped `-rc2+build.99` before extracting `+build.99`, dropping `build_or_revision`. | **Fixed & Verified** — Extracted `+build` metadata ahead of pre-release stripping in `version_engine.py`. |
| `S41-FIX-03` | Medium | `_evaluate_status_from_dates` in `evaluator.py` returned `security_maintenance_only` instead of `maintenance_only` for Node.js 20 (`Maintenance LTS`) prior to `2026-04-30`. | **Fixed & Verified** — Prioritized `maint_d` / `Maintenance LTS` semantics before `sec_d`. |
| `S41-FIX-04` | High | `evaluator.py:116` referenced `.detail.raw_version` instead of `.detail.original_version` on multi-observation version conflicts. | **Fixed & Verified** — Corrected to `.detail.original_version`; verified with multi-observation conflict tests. |
| `S41-FIX-05` | High | `src/reconx/api/routes/tech_lifecycle.py` `/dry-run` and `/evaluate` passed `explicit_options=` instead of `explicit_overrides=`. | **Fixed & Verified** — Fixed keyword argument on both endpoints; verified `200 OK` API tests. |

## 2. Optional Future Enhancements (Post-Stage 41 Backlog — Non-Blocking)

| Backlog ID | Priority | Description |
|---|---|---|
| `S41-ENH-01` | Low | Add opt-in scheduled background refresh helper (explicitly user-enabled only) using ReconX's job system with Stage 40 quota awareness. |
| `S41-ENH-02` | Low | Expand local curated catalogue coverage beyond the initial 37 products (e.g., OS distro backport matrices for Debian/RHEL OpenSSH/Apache packages). |
| `S41-ENH-03` | Low | Live network integration test profile (`@pytest.mark.live_network`) for optional manual validation of the 7 vendor feed schemas when internet access is permitted. |
| `S41-ENV-01` | Info | Pre-existing environment test gaps outside Stage 41 (`test_stage8_workflows.py` excluded, plus pre-existing host/unit baseline failures documented in `STAGE-41-REGRESSION-TEST-REPORT.md`). |
