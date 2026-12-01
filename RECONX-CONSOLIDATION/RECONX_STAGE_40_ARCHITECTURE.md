# ReconX Stage 40 — Architecture Report

**Source Directory:** [src/reconx/core/external_intel/](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/)

---

## 1. Layered Design & Control Flow
```
[CLI / FastAPI REST / Dashboard V2]
         │
         ▼
ExternalIntelService (service.py)
  ├─ resolve_stage40_config() ──▶ 75 params + 6 MANDATORY_PRIVACY_AND_SAFETY_GUARDS
  ├─ UnifiedQueryPlanner (planner.py)
  │     ├─ validate_outbound_identifier()  [Blocks RFC1918 / .local / credentials in URL]
  │     ├─ check_public_submission_gate()  [Requires opt-in + confirm + disclosure]
  │     ├─ ExternalProviderRegistry        [28 profiles / 23 adapters]
  │     ├─ LocalSecretVault                [AES-256-GCM or env var only]
  │     ├─ ExternalIntelCache              [Hit/stale lookup prior to quota burn]
  │     └─ QuotaRateLimitManager           [RPM, day/month budgets, circuit breaker]
  ├─ ExternalExecutionEngine (executor.py)
  │     ├─ Bounded asyncio.Semaphore + paginated fetch
  │     ├─ HTTP 401/403 non-retry + secret masking
  │     └─ HTTP 429 Retry-After cooldown + 5xx circuit open
  ├─ ExternalIntelCorrelator (correlator.py)
  │     ├─ Cross-stage correlation against Stages 9–39
  │     ├─ 8 ConflictKind checks preserved alongside native truth
  │     └─ Stage 22 graph projection (EvidenceProvenanceType.SOURCE_REPORTED)
  ├─ ExternalHistoryTracker (history.py) ──▶ SHA-256 snapshot + temporal diffs
  └─ ExternalIntelRepository (persistence.py) ──▶ 14 SQLite ext_* tables (FK CASCADE)
```

## 2. Core Architectural Invariants
1. **Enrichment Never Overwrites Native Truth:** Every correlated graph edge carries `EvidenceProvenanceType.SOURCE_REPORTED`; native DNS/TLS/IP/Stage 38/Stage 39 disagreements produce `LOCAL_VS_PROVIDER_DISAGREEMENT` rather than mutating upstream tables.
2. **Existing Modules Reused, Not Rewritten:** `crtsh`, `alienvault_otx`, `urlscan`, `wayback`, `commoncrawl`, `hackertarget`, `threatminer`, and `rdap_org` expose unified normalized interfaces bridging ReconX Stages 9, 10, 14, 17, and 27 cleanly (`is_reused_existing=True`). `EnrichmentEngine.enrich_asset` remains intact for legacy callers.
3. **Secret Isolation Across Boundaries:** Credentials stored in SQLite are AES-256-GCM ciphertexts only; the master key resides exclusively in `RECONX_EXT_SECRET_KEY`, `RECONX_SECRET_KEY`, or `0o600` file `data/.ext_intel_master_key`. Neither `ext_provider_registry.config_json`, REST responses, exports, nor Dashboard V2 storage ever handle plaintext secrets at rest.

## 3. Known Architectural Limitations
- Cross-stage native lookups read in-memory Stage 38/39 sessions and explicit `native_context`; full historical cross-stage DB replay across unrelated Stage 10/14 sessions requires passing `native_context` or active Stage 38/39 session objects.
