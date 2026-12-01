# ReconX Stage 40 — Provider Adapter Contract Report

**Authoritative Contract:** [base.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/base.py) (`BaseExternalProviderAdapter`, `ProviderHttpRequest`) & [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py)

---

## 1. Base Adapter Contract Methods
Every operational provider adapter subclasses `BaseExternalProviderAdapter` and satisfies:
- **`profile: ClassVar[ProviderProfile]`**: Declares `provider_id`, `api_version`, `base_url`, explicit `allowed_hosts`, `auth_scheme`, `credential_fields`, `supported_query_types`, `default_rpm_limit`, `default_daily_limit`, `retention_policy`, and `limitations`.
- **`build_request(query_type, identifier, *, secret_fields, page, page_size, config_overrides) -> ProviderHttpRequest`**: Builds a URL validated via `self._safe_url(...)` -> `validate_outbound_provider_url(..., self.profile.allowed_hosts)` guaranteeing HTTPS-only non-private allowlisted destinations.
- **`build_health_request(*, secret_fields) -> Optional[ProviderHttpRequest]`**: Optional low-cost endpoint check (e.g. Shodan `/api-info`).
- **`validate_configuration(secret_fields) -> Tuple[bool, Optional[str]]`**: Refuses `not_suitable` providers and verifies required secret fields are non-empty before network dispatch.
- **`parse_response(raw_body, status_code) -> Any`**: Enforces HTTP error status handling and safe JSON parsing (with CSV/line overrides for HackerTarget and JSONL for CommonCrawl).
- **`normalize_results(parsed_payload, *, query_type, query_identifier, session_id, max_results) -> List[ExternalIntelResult]`**: Outputs canonical entity records with explicit `provider_id`, `api_version`, `provider_confidence_raw`, `provider_confidence_semantics`, and `limitations`.
- **`extract_next_cursor(parsed_payload, current_page) -> Optional[int]`**: Supports bounded pagination up to `max_pages`.

## 2. Verification Summary
- Verified cleanly in [test_stage40_external_intel.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage40_external_intel.py) (`test_stage40_all_23_operational_adapters_section27_contracts`, `PASSED`): all 23 operational adapters pass mock request construction, HTTPS URL validation, credential injection, JSON/text parsing, normalization, and bounded pagination (`Shodan TECH_LOOKUP` 3-page accumulation).

## 3. Limitations
- Live upstream response drift across undocumented third-party API revisions is mitigated by version pinning (`api_version`) and explicit `limitations` metadata; continuous live contract testing requires valid operator API keys.
