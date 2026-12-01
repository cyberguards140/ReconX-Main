# ReconX Stage 40 — Rate-Limit, Quota & Circuit-Breaker Management Report

**Source:** [quota.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/quota.py) (`QuotaRateLimitManager`), [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/persistence.py) (`ext_provider_quotas`)

---

## 1. Multi-Signal Quota & Circuit Architecture
- **Rolling RPM Window:** Deque timestamp window tracking per-60s call counts against `default_rpm_limit` (e.g., VirusTotal `4` rpm, crt.sh `12` rpm).
- **Daily/Monthly Budgets & Warning Threshold:** Tracks `requests_made_day`, `requests_made_month`, `daily_limit`, and `monthly_limit`, flagging `near_limit=True` when usage crosses `quota_warning_threshold_pct` (`80%` default) and `exhausted=True` at limit.
- **Provider Header Ingestion (`_ingest_headers`):** Dynamically parses `X-RateLimit-Remaining`, `X-Rate-Limit-Remaining`, `RateLimit-Remaining`, and `Retry-After` headers, elevating `quota_source` cleanly from `LOCALLY_ESTIMATED` to `PROVIDER_REPORTED`.
- **429 Cooldown & 3-Strike Circuit Breaker:** HTTP `429` activates `cooldown_until`; `>= 3` consecutive transient errors transition `circuit_state` from `CLOSED` -> `OPEN` -> `HALF_OPEN` after cooldown expiry; operators can also freeze any provider via `pause_provider_quota(id, True)`.

## 2. Verification Summary
- `test_stage40_quota_429_401_no_retry_and_circuit_breaker`: verified `Retry-After: 120` & `X-RateLimit-Remaining: 0` transition to `exhausted=True` + cooldown, and 3x HTTP `503` open the circuit breaker (`CircuitState.OPEN`).
