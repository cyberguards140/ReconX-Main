# STAGE 41 — Lifecycle Data Sources & Freshness Policy

**Audit Date:** 2026-11-29  
**Source Modules:** [providers.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/providers.py) (`589` lines), [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/catalogue.py), [evaluator.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/evaluator.py)

---

## 1. Documented External Source Adapters (7 Total)

All 7 external adapters inherit `BaseExternalProviderAdapter` from Stage 40 and register cleanly onto Stage 40's `external_provider_registry` (`register_stage41_lifecycle_providers()`):

| Provider ID | Display Name | Official Endpoint Pattern | Auth Required | Purpose |
|---|---|---|---|---|
| `endoflife_date` | endoflife.date API v1 | `https://endoflife.date/api/v1/products/{product}` | None (public) | Cross-product EOL cycles, LTS flags, support & EOL dates |
| `github_releases` | GitHub Releases API | `https://api.github.com/repos/{owner}/{repo}/releases` | Optional PAT (60/hr vs 5,000/hr) | Official GitHub project release tags & dates |
| `nodejs_dist` | Node.js Official Distribution Index | `https://nodejs.org/dist/index.json` | None | Authoritative Node.js release history & LTS codenames |
| `pypi_json` | PyPI Package JSON API | `https://pypi.org/pypi/{pkg}/json` | None (`User-Agent` set) | Python ecosystem package versions & release dates |
| `npm_registry` | npm Public Registry API | `https://registry.npmjs.org/{pkg}` | None (HTTP 429 pacing) | JS frontend/library package dist-tags & version timestamps |
| `python_devguide` | Python Devguide / PEP Release Cycle | `https://peps.python.org/api/release-cycle.json` | None | Official Python branch lifecycle statuses & EOL dates |
| `php_releases` | PHP Official Releases JSON | `https://www.php.net/releases/?json&max=100` | None | Official PHP branch & latest patch releases |

## 2. Explicit Freshness Classes & TTL Enforcement (`DataFreshnessClass`)

| Freshness Class | Parameter Flag | Default TTL | Behavior When Expired |
|---|---|---|---|
| `realtime_volatile` | `freshness_release_ttl_seconds` | Configurable (`1h` guideline) | Marked `stale` immediately upon expiry |
| `release_feed` | `--release-ttl` | `21,600s` (`6 hours`) | `freshness_state="stale"` |
| `lifecycle_policy` | `--policy-ttl` | `86,400s` (`24 hours`) | If `allow_stale_lifecycle_data=False`, engine refuses confident active assertions and falls back to `LifecycleStatus.UNKNOWN` |
| `local_curated_catalogue` | `--local-ttl` | `604,800s` (`7 days`) | Curated baseline offline mode remains deterministic and labeled clearly |

Verified in `test_stage41_freshness_ttl_enforcement` ([test_stage41_tech_lifecycle.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage41_tech_lifecycle.py#L217-L238)).
