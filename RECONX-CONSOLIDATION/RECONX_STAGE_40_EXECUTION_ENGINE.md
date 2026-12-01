# ReconX Stage 40 — Asynchronous Execution Engine Report

**Source:** [executor.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/executor.py) (`ExternalExecutionEngine`)

---

## 1. Execution Mechanics & Isolation Guarantees
- **Bounded Async Concurrency:** Executes planned providers concurrently behind `asyncio.Semaphore(max(1, min(config.max_concurrency, 16)))`.
- **Pluggable Transport (`HttpFetcherCallable`):** Supports live `httpx.AsyncClient(timeout=timeout_sec, follow_redirects=False)` alongside deterministic mock transports for offline/fixture verification.
- **No Cost-Bearing Retries & Auth Fail-Fast:** HTTP `401`/`403` NEVER retry (`attempts == 1`), mark `ProviderHealthState.AUTHENTICATION_FAILED`, and redact credentials from recorded error messages. Cost-bearing queries (`cost > 1` or `requires_subscription=True`) restrict `max_attempts = 1` under `no_cost_retries_only=True` (enforced mandatory guard).
- **Partial Failure Isolation:** Individual provider timeouts, `429` rate limits, `5xx` outages, or malformed payloads emit transparent `failed` / `rate_limited` / `auth_failed` `QueryExecutionRecord` entries without aborting parallel healthy providers (`status="partial"`).
- **Response Size Ceiling & Pagination:** Enforces `max_response_bytes` (`2,097,152` default) and paginated cursor traversal up to `max_pages`.
- **Cancellation Checkpoints:** Checks `is_cancelled()` before each provider launch and between paginated requests.

## 2. Verification Summary
- Passed partial failure isolation (`google_dns` 200 vs `cloudflare_doh` 429 & `TimeoutError` — `16.19 ms`), HTTP `401` single-attempt fail-fast (`61.84 ms`), Shodan 3-page pagination, and session cancellation (`cancel_session_roundtrip`, `44.69 ms`).
