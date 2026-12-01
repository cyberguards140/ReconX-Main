# STAGE 41 — Version Normalization & Non-Fabrication

**Audit Date:** 2026-11-29  
**Source Module:** [version_engine.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/version_engine.py) (`410` lines), reusing Stage 20 [normalizer.py](file:///data/home/Downloads/ReconX/src/reconx/core/versions/normalizer.py)

---

## 1. Supported Version Formats (`VersionFormat` — 9 Formats)

1. `semver` — Standard `MAJOR.MINOR.PATCH` (with optional `v` prefix, product prefix e.g. `nginx/1.24.0`, pre-release channel, and `+build` metadata).
2. `partial_major_minor` — Two-part versions such as `5.4` or `1.26`.
3. `major_only` — Single major token such as `20` (e.g. Node 20 major disclosure).
4. `calver` — Date-based versioning such as `2024.04.1`, `2024.04`, `2026-01-15`, or compact `20260115`.
5. `openssh_p_release` — OpenSSH portable tags such as `8.9p1` cleanly capturing `p1` in `build_or_revision` without forcing a numeric patch.
6. `distro_package` — OS distribution-patched versions such as `8.9p1 Ubuntu-3ubuntu0.10`, extracting `distribution_suffix = "Ubuntu-3ubuntu0.10"`.
7. `vendor_custom` — Custom revision schemes.
8. `version_range` — Range constraints such as `>=18.0 <19.0`, `1.20.x`, `^18.2.0` (`_RANGE_RE` specifically avoids misclassifying distro hyphens like `Ubuntu-3ubuntu0.10` as hyphen ranges).
9. `unknown_unparseable` — Markers (`unknown`, `n/a`, `none`, `null`, `masked`, `latest`, `stable`) or unparseable banners.

## 2. Strict Non-Fabrication Enforcement

`LifecycleVersionEngine.parse_version()` enforces the mandatory guard `never_fabricate_version_parts`:
- `"5.4"` normalizes to `normalized_version = "5.4"`, `major = 5`, `minor = 4`, **`patch = None`**, `version_format = VersionFormat.PARTIAL_MAJOR_MINOR` — never fabricated into `"5.4.0"`.
- `"3.14.0-rc2+build.99"` preserves both `release_channel = ReleaseChannel.RC` and `build_or_revision = "build.99"` (verified directly in `test_stage41_version_normalization_and_non_fabrication` after adding pre-strip `+build` extraction ahead of Stage 20's `-rc2` slice).
- Original unparsed string is always preserved verbatim inside `original_version` (`raw_version` column in SQLite `tl_version_observations`).

## 3. Release Channels (`ReleaseChannel` — 9 Channels)

`stable`, `lts`, `beta`, `alpha`, `preview`, `nightly`, `rc`, `maintenance`, `unknown`.
