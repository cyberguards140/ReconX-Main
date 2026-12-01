# STAGE 42 — External Provider Health & Auth-State Intelligence

**Implementation:** [providers_health.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/providers_health.py) extending Stage 40 `external_intel_service` & Stage 41 adapters.

---

## 1. Quota-Safe & Credential-Honest Assessment (`35` Providers)

`ProviderHealthInspector.inspect_all(...)` audits all registered external intelligence providers (`35` total across Stages 40 & 41) without wasting paid API quota or misclassifying unconfigured integrations as broken:

| Provider State Observed | `auth_state` | `connectivity_state` | `overall_health` | Semantics |
|---|---|---|---|---|
| Unauthenticated public feed (e.g., `endoflife_date`, `crt_sh`, `bgpview`) | `not_required` | `available_unprobed` (or `reachable` on `probe_live=True`) | `healthy` | Ready for consented lookups |
| Authenticated feed without key/env (e.g., `shodan`, `censys`, `virustotal`) | `auth_required` | `unprobed_auth_required` | `auth_required` | **Live ping skipped cleanly** to save quota; not marked broken |
| Live probe returns HTTP `401` / `403` | `auth_failed` | `reachable_auth_failed` | `auth_failed` | Credential present but invalid/revoked |
| Circuit breaker open / manual pause / HTTP `429` | `configured`/`not_required` | `temporarily_unavailable` | `rate_limited` | Cooldown active per Stage 40 `QuotaRateLimitManager` |
| Disabled in Stage 40 registry | — | `disabled` | `disabled_by_user` | User intentionally disabled provider |

---

## 2. Live Host Metrics (`quick_local_health`)

- **Total Providers Evaluated:** `35` (`20` `not_required`, `15` `auth_required` in provider breakdown; `11` active unconfigured `auth_required`, `5` `disabled_by_user`, `19` enabled public/built-in `healthy` across Stage 42 tool summary records).
- Verified directly under mock HTTP pings (`200`, `401`, `429`) and live vault resolution in `test_stage42_capabilities_dependencies_and_provider_health`.
