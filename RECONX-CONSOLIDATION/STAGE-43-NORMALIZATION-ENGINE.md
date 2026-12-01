# STAGE 43 — Normalization Engine Specification (`v43.1.0`)

**Implementation:** [normalizers.py](file:///data/home/Downloads/ReconX/src/reconx/core/deduplication/normalizers.py) (`UniversalNormalizerEngine`)

## Safeguards Implemented & Verified

1. **Original Value Preservation:** Every `NormalizedRepresentation` retains `original_value` untouched alongside `normalized_value`, `canonical_key`, `comparison_key`, and `distinguishing_attrs`.
2. **Rejection Without Fabrication:**
   - Invalid IPs (`999.999.999.999`), out-of-range ports/ASNs, empty strings -> `NormalizationStatus.FAILED` / `REJECTED`.
   - Scheme-less strings submitted as `url` (`api.example.com/users`) -> `NormalizationStatus.AMBIGUOUS` (refuses to guess `http://` vs `https://`).
   - Malicious schemes (`javascript:`, `data:`, `file:`) & null bytes -> `NormalizationStatus.REJECTED`.
3. **Secret Token Scrubbing Before Key Generation:** Query parameters such as `?token=SECRET123&page=2` pass through `scrub_secret_query_values(...)`, keeping both distinguishing parameter *names* (`page,token`) intact while replacing sensitive token *values* with `[REDACTED]`.
4. **Reuse of Existing Tested Helpers:** Calls Stage 9 `domain_normalizer`, Stage 39 `normalize_ip_address`, Stage 34 `CanonicalEndpointNormalizer`, Stage 38 `normalize_tech_identity`, Stage 41 `LifecycleVersionEngine`, and Stage 7 `SensitiveDataScrubber` rather than duplicating logic.
