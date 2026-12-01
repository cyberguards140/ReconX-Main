# STAGE 41 — Known Limitations & Scope Boundaries

**Audit Date:** 2026-11-29  
**Classification Scope:** Honest engineering disclosure per ReconX certification rules.

---

## 1. Documented Technical & Operational Limitations

1. **External Vendor Feeds Verified via Mock HTTP Transport Only:**
   All 7 Stage 40 external lifecycle adapters (`endoflife_date`, `github_releases`, `nodejs_dist`, `pypi_json`, `npm_registry`, `python_devguide`, `php_releases`) are implemented, SSRF-protected, consent-gated, and verified against deterministic mock HTTP payloads. Live internet polling against third-party endpoints was intentionally not executed during offline automated test runs.
2. **Curated Baseline Static Window (`37` Products / `31` Policies):**
   Without enabling opt-in external refreshes or importing updated JSON datasets via `import-dataset`, lifecycle knowledge relies on the curated local baseline snapshot (`last_verified_at: 2026-11-28`) and dynamic evaluation against `as_of_date`. Uncatalogued proprietary or niche software evaluates cleanly as `LifecycleStatus.UNKNOWN` rather than guessing EOL dates.
3. **Partial & Range Version Ambiguity:**
   Detections carrying only major or `major.minor` granularity (e.g., `"5.4"`, `"20"`, `">=18.0 <19.0"`) never fabricate missing patch digits (`5.4` never becomes `5.4.0`). Intra-branch patch comparison for partial versions reports `version_comparison_inconclusive` when patch ordering is ambiguous.
4. **Upstream Date & Rate Constraints:**
   - GitHub Releases REST API is rate-limited to `60 req/hr` unauthenticated unless the user configures a PAT inside Stage 40's `LocalSecretVault` (`5,000 req/hr`).
   - `npm_registry` enforces burst `429` throttling; Stage 40's circuit breaker and cooldown protect against cascading retries.
   - Closed-source / managed cloud platforms (e.g., `cloudflare`, `aws-cloudfront`, proprietary `microsoft-iis` patches tied to Windows Server builds) may lack public per-request semantic API release feeds, surfacing explicit `unknown_fields` instead of fabricated dates.
5. **Non-Vulnerability Boundary:**
   By architectural design and mandatory guard lock, Stage 41 **never** infers CVE exposure, severity ratings, or exploitability from an `end_of_life` or outdated version status.
