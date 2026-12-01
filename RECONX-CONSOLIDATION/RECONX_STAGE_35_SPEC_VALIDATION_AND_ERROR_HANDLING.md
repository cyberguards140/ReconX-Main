# ReconX Stage 35 — Specification Validation & Error Handling

## 1. Explicit Validation States (Never Conflating Absent Docs with Parse Failure)

Every specification receives an explicit `SpecValidationStatus`:
- `valid`: Zero errors or warnings.
- `valid_with_warnings`: Normalized cleanly with advisory findings (`MISSING_INFO_TITLE`, `DUPLICATE_OPERATION_ID`, `UNDECLARED_PATH_PARAMETER`, `PATH_PARAM_NOT_REQUIRED`, `UNDEFINED_SECURITY_SCHEME`, `CIRCULAR_REF`, `REF_BOUND_EXCEEDED`).
- `partially_parsed`: Structural errors occurred (e.g., `MISSING_INFO_VERSION`? no — error severity like `INVALID_PATH_LEADING_SLASH`, `UNRESOLVED_INTERNAL_REF`, unparsed path items), yet operations/components were extractable and preserved rather than silently discarded.
- `invalid`: Root object malformed or zero valid structure recovered.
- `unsupported_version` / `unsupported_format`: Explicit version/format outside OpenAPI 3.0–3.2, Swagger 2.0, JSON Schema.
- `import_failed` / `retrieval_failed`: Local file read, YAML/JSON security bound rejection, or HTTP transport error recorded cleanly on session diagnostics.
- `not_validated`: Validation explicitly turned OFF via `--no-validate` / `enable_validation=False`.

## 2. Diagnostic Detail Contract

Each `SpecValidationIssue` carries `severity` (`error|warning|info`), machine `code`, human-readable `message`, JSON Pointer `pointer`, and `section`. All issues are persisted in SQLite (`api_schema_documents.validation_issues_json`) and exposed via CLI `show` and REST API `/sessions/{id}`.
