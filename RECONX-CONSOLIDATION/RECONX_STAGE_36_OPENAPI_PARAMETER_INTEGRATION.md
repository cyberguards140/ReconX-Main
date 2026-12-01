# ReconX Stage 36 — OpenAPI & Swagger Parameter Integration Report

## 1. Stage 35 Consumption Model (`ingestion.py`)

`StageParameterIngestor` consumes discovered/imported Stage 35 `ApiSchemaSession` objects directly (whether referenced by explicit `--stage35-session` / API `stage35_session_id` or automatically matched within strict target boundary via `api_schema_service.list_sessions`).

For every `NormalizedSpecDocument` -> `NormalizedOperation`:
1. **Operation Parameters (`op.parameters`)**: Maps `path`, `query`, `header`, `cookie`, `formData`, `body` cleanly; captures `schema_type`, `schema_format`, `enum_values`, `pattern`, `deprecated` (from both operation and parameter), `required` flag, and redacted defaults.
2. **Headers & Cookies Separation**: Any documented `in: header` or `in: cookie` parameter additionally emits a classified `HeaderCookieRecord` linked via `param_key_id`.
3. **Request Bodies (`raw_content` & `op.request_bodies`)**: Parses full redacted OpenAPI/Swagger document trees through `BodyPropertyExtractor`, supporting both OpenAPI 3.x `requestBody.content.<mediaType>.schema` and Swagger 2.0 normalized body fallbacks.
4. **Provenance**: Each parameter carries `ParameterEvidenceType.EXPLICITLY_DOCUMENTED` (and `EXTRACTED_FROM_REQUEST_BODY` for nested body properties) with `confidence=0.98`/`0.95` and exact `spec.source_location#paths/...` pointer references.
5. **Toggle Support**: Controlled cleanly via `enable_spec_parameter_extraction` (`--spec-params / --no-spec-params`).
