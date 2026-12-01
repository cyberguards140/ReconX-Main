# ReconX Stage 35 — OpenAPI 3.x Parser & Normalization Report

## 1. Supported OpenAPI Versions & Exact Preservation

Implemented in `SpecParserEngine._normalize_openapi3` (`src/reconx/core/api_schema/parsers.py`):
- **OpenAPI 3.0.x**: Full extraction of `info`, `servers`, `tags`, `externalDocs`, `security`, `paths`, path-item `parameters`/`servers`, operation parameters (`query`, `header`, `path`, `cookie`), `requestBody` media types & schemas, `responses` & headers, and `components` (`schemas`, `parameters`, `responses`, `requestBodies`, `headers`, `securitySchemes`, `examples`, `links`, `callbacks`, `pathItems`).
- **OpenAPI 3.1.x**: Handles JSON Schema Draft 2020-12 type arrays (e.g. `["string", "null"]` serialized cleanly as `"string|null"`), `$defs` references inside components, and top-level `webhooks` normalized cleanly into `/webhooks/{name}` operation records while preserving exact `declared_version`.
- **OpenAPI 3.2.x Compatibility**: Supports verifiable OAS 3.2 `query` HTTP method operations and path-item `additionalOperations` when `enable_openapi32=True`, while keeping unknown future `4.x` versions marked `unsupported_version`.

## 2. Parameter Inheritance & Security Semantics

1. Path-item `parameters` are inherited by each operation on that path, with operation-level parameters overriding matching `(name, location)` pairs without mutating sibling operations.
2. Top-level `servers` interpolate `variables.<name>.default` into `resolved_base_url`. External server hosts (differing from target domain) respect `include_external_servers` (OFF by default).
3. Top-level `security` requirements apply globally to operations unless the operation explicitly defines `security` (including `security: []`, which cleanly overrides global authentication requirements with zero auth).
4. Composition keywords (`allOf`, `anyOf`, `oneOf`, `not`) are indexed on components and request/response body schemas, merging `allOf` property sets without losing required-field provenance.
