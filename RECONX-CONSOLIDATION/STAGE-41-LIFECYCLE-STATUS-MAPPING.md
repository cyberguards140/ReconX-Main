# STAGE 41 — Lifecycle Status Mapping & Date Evaluation

**Audit Date:** 2026-11-29  
**Source Modules:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/models.py), [evaluator.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/evaluator.py)

---

## 1. 12-State Normalized Lifecycle Vocabulary (`LifecycleStatus`)

1. `current`
2. `supported`
3. `maintenance_only`
4. `security_maintenance_only`
5. `deprecated`
6. `end_of_support_announced`
7. `end_of_life`
8. `unsupported`
9. `extended_support`
10. `legacy_but_supported`
11. `unknown`
12. `conflicting_information`

## 2. Dynamic Date Evaluation Rules (`_evaluate_status_from_dates`)

Instead of relying on static strings, `LifecycleRuleEngine` evaluates vendor dates dynamically relative to `as_of_date`:
- If `as_of >= eol_effective_date`:
  - Returns `EXTENDED_SUPPORT` if `extended_support_end` exists and `as_of < extended_support_end`.
  - Otherwise returns `END_OF_LIFE`.
- Else if `standard_support_end` exists and `as_of >= standard_support_end`:
  - Returns `MAINTENANCE_ONLY` when inside `maintenance_support_end` OR when vendor terminology specifies `Maintenance LTS` / `MAINTENANCE_ONLY`.
  - Returns `SECURITY_MAINTENANCE_ONLY` when within `security_support_end`.
- Else if `(eol_effective_date - as_of).days <= upcoming_eol_window_days` (with `eol_announced_date` or `standard_support_end`):
  - Returns `END_OF_SUPPORT_ANNOUNCED`.
- Verified dynamically on Node.js 20.11.0 (EOL `2026-04-30`): returns `MAINTENANCE_ONLY` on `2026-01-15` and `END_OF_LIFE` on `2026-11-28`, while `vulnerability_status` remains `"not_assessed_by_lifecycle_stage"`.

## 3. Vendor Terminology Mapping (`map_vendor_terminology`)

Maps real-world vendor phrasing cleanly:
- `"Active LTS"`, `"active support"`, `"supported"`, `"mainstream support"` -> `SUPPORTED`
- `"Maintenance"`, `"Maintenance LTS"` -> `MAINTENANCE_ONLY`
- `"Security"`, `"Security Support Only"`, `"LTS Extended Support"` -> `SECURITY_MAINTENANCE_ONLY`
- `"Extended"`, `"Extended Support"` -> `EXTENDED_SUPPORT`
- `"Legacy"`, `"Distro Backport Maintained"` -> `LEGACY_BUT_SUPPORTED`
- `"EOL"`, `"End-of-Life"`, `"security_fixes_ended"` -> `END_OF_LIFE`
- Unrecognized strings -> `UNKNOWN` (no guessing).
