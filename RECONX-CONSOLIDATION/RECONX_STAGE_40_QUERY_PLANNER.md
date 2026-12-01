# ReconX Stage 40 — Provider-Independent Query Planner & Dry-Run Report

**Source:** [planner.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/planner.py) (`UnifiedQueryPlanner`) & `ext_query_plans` table

---

## 1. Deterministic Planning Pipeline
Before touching any transport layer, `UnifiedQueryPlanner.build_plan(...)` evaluates every candidate provider through an ordered gate chain:
1. **Outbound Identifier & Scope Check (`validate_outbound_identifier`):** Rejects private RFC1918/loopback/link-local/cloud metadata IPs, sensitive suffixes (`.local`, `.internal`, `.corp`), credentialed URLs, and user `sensitive_domain_patterns`. Returns blocked plan with `0` outbound calls.
2. **Provider & Category Selection Filters:** Filters to `selected_providers`, `selected_categories`, and boolean category toggles (`enable_*_providers`).
3. **Reference-Only & Capability Check:** Excludes `not_suitable` reference profiles (`adapter is None`) and logs explicit skip reason when `query_type` is unsupported.
4. **Enabled & Reuse Checks:** Skips disabled providers and skips bridged adapters when `reuse_existing_adapters=False`.
5. **Public Submission Gate:** Blocks `URL_SCAN_SUBMIT` unless explicit disclosure + opt-in + confirmation flags are ALL `True`.
6. **Credential Check:** Inspects `LocalSecretVault.resolve_secret_fields` without exposing secrets.
7. **Cache Pre-Check:** Marks `will_hit_cache=True`, `expected_requests=0`, `estimated_quota_impact=0` on cache hits before deducting from `per_run_request_budget`.
8. **Budget & Quota/Circuit Check:** Enforces `per_run_request_budget`, `QuotaRateLimitManager.can_execute`, RPM window, daily/monthly budgets, manual pauses, and open circuits.

## 2. Dry-Run Verification
- Verified in `test_stage40_query_planner_dry_run_and_all_skip_reasons`, CLI `plan`, API `POST /api/v1/external-intel/plan`, and benchmark `quota_exhausted_skip` (`1.72 ms`): **strictly ZERO outbound HTTP calls** are made during dry-run planning.
