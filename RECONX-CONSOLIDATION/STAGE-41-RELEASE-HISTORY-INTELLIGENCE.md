# STAGE 41 — Release History Intelligence

**Audit Date:** 2026-11-29  
**Source Modules:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/models.py), [evaluator.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/evaluator.py), [providers.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/providers.py)

---

## 1. Release Record Data Model (`ReleaseHistoryRecord`)

Every release tracked in `VendorProductCatalogue` and SQLite `tl_release_records` maintains:
- `release_rec_id`, `product_id` (cascade FK to `tl_vendors_products`)
- `version_str`, `channel` (`ReleaseChannel`: `stable`, `lts`, `rc`, `beta`, `alpha`, `preview`, `nightly`, `maintenance`, `unknown`)
- `release_date`, `branch`, `deprecated_branch`
- `is_maintenance`, `is_security_only`
- `release_notes_summary`, `source_name`, `source_url`, `collected_at`

## 2. Three-Tier Latest Version Surface

`LifecycleRuleEngine` computes three distinct reference points per evaluation instead of collapsing everything to "latest version":
1. **`latest_known_release`** — Highest version across matched product policies and fetched release feeds (`_pick_latest_release`).
2. **`latest_supported_release`** — Highest version among branches currently evaluated as `current`, `supported`, `maintenance_only`, or `security_maintenance_only` as of `as_of_date` (`_pick_latest_supported_release`).
3. **`latest_security_release`** — Highest release among branches receiving active/security maintenance (`_pick_latest_security_release`).

## 3. CLI & API Surface

Operators can inspect normalized branch & release history for any product via:
- CLI: `reconx tech-lifecycle releases <product_id>` / `reconx eol product <product_id>`
- API: `GET /api/v1/tech-lifecycle/catalogue/{product_id}`
- Opt-in refresh feeds (`github_releases`, `nodejs_dist`, `pypi_json`, `npm_registry`, `php_releases`) ingest release tags/dates directly into `VendorProductCatalogue` and `tl_release_records`.
