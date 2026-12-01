# STAGE 41 — Scheme-Aware Version Comparison

**Audit Date:** 2026-11-29  
**Source Module:** [version_engine.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/version_engine.py) (`LifecycleVersionEngine.compare_versions`)

---

## 1. Seven Explicit Comparison Outcomes (`VersionComparisonOutcome`)

1. `current` — Detected version matches or exceeds latest known release in scope.
2. `newer_release_available` — Detected version is older than `latest_known_release` while branch status is unknown or unsupported-branch delta applies.
3. `newer_supported_release_available` — Newer patch/minor/major exists within a supported branch or supported newer branch.
4. `maintenance_only_branch` — Detected version belongs to a branch in `maintenance_only` or `security_maintenance_only`.
5. `past_published_support_date` — Detected version lies on a branch past its published `eol_effective_date` / `unsupported`.
6. `lifecycle_unavailable` — No lifecycle policy exists to interpret comparative support risk.
7. `version_comparison_inconclusive` — Partial/range/unparseable detection cannot be deterministically ordered against the target version string.

## 2. Scheme-Aware Safety Guards

Verified by `test_stage41_version_comparison_scheme_aware` ([test_stage41_tech_lifecycle.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage41_tech_lifecycle.py#L141-L153)):
- **Partial Versions (`"5.4"` vs `"5.4.8"`):** Does not guess patch equality (`5.4.0 < 5.4.8`); marks `version_comparison_inconclusive` if ambiguity prevents deterministic patch ordering, while still comparing major/minor cleanly when major differs (e.g. `5.4` vs `8.2.0`).
- **Range & Unparseable Inputs (`">=18.0 <19.0"`, `"custom-build-xyz"`):** Avoids bogus string sorting (`"9.0" > "10.0"`); emits `version_comparison_inconclusive` (or `past_published_support_date` if matched branch itself is EOL).
- **CalVer & SemVer Numerically Ordered:** Integer tuple comparisons handle `1.24.0 < 1.26.3` and CalVer dates cleanly.
