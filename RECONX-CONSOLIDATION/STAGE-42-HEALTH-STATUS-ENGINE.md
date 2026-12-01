# STAGE 42 — 12-Dimension / 22-State Transparent Health Status Engine

**Implementation:** [evaluator.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/evaluator.py) & [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/models.py)

---

## 1. The 12 Independent Health Dimensions

Every evaluated tool produces 12 explicit `HealthDimensionRecord` rows stored in SQLite table `th_health_dimensions` (`12` per tool; verified `24` rows for `2` tools in FK cascade tests):

1. `installation` — binary candidate presence (`installed` / `missing`)
2. `executable` — execute bit, file existence, permissions (`executable` / `missing` / `not_executable` / `permission_denied` / `not_applicable`)
3. `version_detection` — normalized version & identity verification (`detected` / `identity_mismatch` / `skipped_missing` / `failed`)
4. `version_compatibility` — adapter version window & parameter check (`fully_compatible_tested` .. `incompatible`)
5. `dependency` — runtime/package/CA/wordlist dependency check (`satisfied` / `dependency_missing` / `optional_missing`)
6. `configuration` — parameter schema & setting validity (`valid` / `invalid`)
7. `adapter` — Level-5 adapter availability (`registered` / `adapter_unavailable`)
8. `provider_connectivity` — external API reachability & circuit breaker (`reachable` / `available_unprobed` / `unprobed_auth_required` / `unavailable` / `not_applicable`)
9. `authentication` — Stage 40 vault/env credential status (`not_required` / `configured` / `auth_required` / `auth_failed`)
10. `execution` — harmless CLI diagnostic check (`passed` / `execution_failed` / `not_run`)
11. `lifecycle` — Stage 41 EOL/support context (`current` .. `end_of_life` / `unknown`)
12. `user_enabled` — persistent user toggle in `th_config_settings` (`enabled` / `disabled_by_user`)

---

## 2. 22 Health & Operational States Supported Across the Model

`ToolHealthState` distinguishes exact failure modes instead of overloading a boolean "healthy/unhealthy":
`healthy`, `missing`, `not_installed`, `not_executable`, `permission_denied`, `version_detection_failed`, `incompatible_version`, `unsupported_version`, `outdated`, `config_invalid`, `dependency_missing`, `auth_required`, `auth_failed`, `provider_unavailable`, `rate_limited`, `execution_failed`, `adapter_unavailable`, `partially_available`, `disabled_by_user`, `disabled_by_policy`, `unknown`, `degraded`.

**Precedence guarantees truth:** `disabled_by_policy` -> `disabled_by_user` -> provider (`rate_limited` -> `auth_failed` -> `auth_required` -> `unavailable`) -> `missing` -> `permission_denied` -> `not_executable` -> `INCOMPATIBLE_VERSION` -> `COMPAT_UNSUPPORTED` -> `VERSION_DETECTION_FAILED` -> `DEPENDENCY_MISSING` -> `CONFIG_INVALID` -> `EXECUTION_FAILED` -> `ADAPTER_UNAVAILABLE` -> Stage 41 `end_of_life` -> `OUTDATED` -> `HEALTHY`.
