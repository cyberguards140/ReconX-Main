# ReconX Stage 38 — Version Extraction Report

## 1. Precision Classification (`VersionPrecision` Enum)
Implemented across `models.py`, `rules.py`, `ingestion.py`, `correlator.py`:

| Precision Level | Source Criteria |
|---|---|
| `explicit_disclosed` | Explicitly declared in HTTP headers, meta `<generator>` tags, OpenAPI `info.version`, JS license banners (`/*! React v18.2.0 */`), or Stage 19 service banners |
| `strongly_inferred` | Library version inferred from Stage 31 `AssetLibraryIdentification` or `HttpxAdapter` external tool signals |
| `partially_identified` | Extracted via filename/path pattern (`asset_path_regex`, e.g., `jquery-3.7.1.min.js`) |
| `conflicting` | Multiple distinct normalized versions detected for the same technology within one application |
| `unknown` | Technology detected with no extractable version token |

## 2. Configurable Matching Policies (`VersionMatchingPolicy`)
- **`conservative_exact_first`** (default): Retains all precision classes transparently without guessing implicit patch levels.
- **`strict_disclosed_only`**: Activated in preset `strict_explicit_only` (`ingestion.py:173`); strips non-disclosed inferred/path version hints so only `EXPLICIT_DISCLOSED` versions remain.
- **`include_asset_hints_flagged`**: Activated in `historical_version_audit` to audit bundle/path version drift alongside explicit headers.
- Tested in `test_stage38_version_policies_dedup_and_conflicts` (jQuery `3.6.0` vs `3.7.1` -> `CONFLICTING`; Redis external hint suppressed in `strict_explicit_only` while Next.js `14.2.1` retained).
