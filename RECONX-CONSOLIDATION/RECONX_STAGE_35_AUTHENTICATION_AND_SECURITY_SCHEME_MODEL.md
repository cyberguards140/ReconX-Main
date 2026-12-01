# ReconX Stage 35 — Authentication & Security Scheme Model Report

## 1. Normalized Scheme Extraction (`NormalizedSecurityScheme`)

Across OpenAPI 3.0/3.1/3.2 `components.securitySchemes` and Swagger 2.0 `securityDefinitions`:
- Captures `scheme_name`, `scheme_type` (`apiKey`, `http`, `oauth2`, `openIdConnect`, `mutualTLS`), `http_scheme` (`bearer`, `basic`, etc.), `bearer_format`, `api_key_name`, `api_key_in` (`header`, `query`, `cookie`), `flows` (`authorizationUrl`, `tokenUrl`, `refreshUrl`, `scopes`), `open_id_connect_url`, declared scopes, and `is_global` indicator.
- Swagger 2.0 `basic` maps cleanly to `scheme_type="http", http_scheme="basic"` without losing source semantics.

## 2. Operation-Level Auth Inheritance & Override Semantics

- Top-level `security` entries are normalized onto `spec.global_security` and inherited by operations that omit an operation-level `security` key (`security_inherited_from_global=True`).
- Operations explicitly specifying `security: []` override global security cleanly with zero requirements, accurately distinguishing intentionally unauthenticated endpoints (e.g. `/health`) from authenticated operations.
- References to undefined schemes trigger `UNDEFINED_SECURITY_SCHEME` warnings in `SpecValidator`.
- Correlation inspects `auth_discrepancy` between specification security requirements and Stage 34's `auth_required` signal without mutating or exploiting credentials.
