# ReconX Stage 40 — Provider Health & Reliability Report

**Source:** [registry.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/registry.py) (`mark_health`), [quota.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/quota.py), [service.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/service.py) (`health_check_provider_async`)

---

## 1. Health State Taxonomy (`ProviderHealthState`)
Every provider tracks real-time state across `HEALTHY`, `DEGRADED`, `RATE_LIMITED`, `AUTHENTICATION_FAILED`, `QUOTA_EXHAUSTED`, `UNAVAILABLE`, `DISABLED`, `NOT_CONFIGURED`, and `UNKNOWN`, recording `last_success_at`, `last_failure_at`, and redacted `last_error` in `ext_provider_registry`.

## 2. Reliability Mechanisms Verified
- **Passive vs Active Readiness Check:** `health_check_provider_async(pid)` validates credential presence (`NOT_CONFIGURED` vs `HEALTHY`) locally by default without making unwarranted external calls unless explicitly invoked with `probe_target` / mock transport.
- **401/403 Auth Guard:** Transitions immediately to `AUTHENTICATION_FAILED` in 1 attempt (`no retry`), alerting the operator via CLI/API/Dashboard without triggering ban/lockout loops.
- **429 Backoff & 5xx Circuit Breaker:** Transitions cleanly to `RATE_LIMITED` / `CircuitState.OPEN` after 3 consecutive failures (`CLOSED -> OPEN -> HALF_OPEN`), recovering cleanly to `CLOSED` / `HEALTHY` upon successful probe.
- **Partial Execution Transparency:** Failed providers never mark an entire multi-provider run healthy (`status="partial"` vs `"completed"`).
