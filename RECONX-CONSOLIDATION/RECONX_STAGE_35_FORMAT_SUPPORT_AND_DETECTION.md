# ReconX Stage 35 — Format Support & Non-Coercive Detection Engine

## 1. Format Classification Model

Stage 35 strictly separates **syntax serialization** (`RepresentationFormat`: `json`, `yaml`, `sdl`, `unknown`), **format family** (`SpecFormatFamily`), **specific format** (`SpecFormat`), and **exact declared version** (`declared_version`). Unsupported versions or external formats are never coerced or silently downgraded into OpenAPI 3.0.

## 2. Supported & Detected-Unsupported Matrix

| Detected Format | `SpecFormat` Enum | Family | Parse & Normalize? | Validation Status Behavior |
|---|---|---|---|---|
| OpenAPI `3.0.x` | `openapi_3_0` | `openapi` | Supported (JSON & YAML) | Validated against OAS 3.0 rules |
| OpenAPI `3.1.x` | `openapi_3_1` | `openapi` | Supported (JSON & YAML, webhooks, nullable arrays) | Validated against OAS 3.1 rules (gated by `enable_openapi31`) |
| OpenAPI `3.2.x` | `openapi_3_2` | `openapi` | Supported for verified OAS 3.2 constructs (`QUERY`, `additionalOperations`) | Preserves exact `3.2.x` string (gated by `enable_openapi32`) |
| OpenAPI other (e.g. `4.x`, `1.x`) | `unknown` | `openapi` | Recorded only (`is_supported=False`) | `unsupported_version` |
| Swagger `2.0` | `swagger_2_0` | `swagger` | Supported (JSON & YAML) | Validated against Swagger 2.0 rules (gated by `enable_swagger2`) |
| Swagger `1.x` | `unknown` | `swagger` | Recorded only (`is_supported=False`) | `unsupported_version` |
| JSON Schema Draft 4/6/7/2019-09/2020-12 | `json_schema_draft_*` | `json_schema` | Supported (components, `$defs`/`definitions`, internal `$ref`) | Validated as JSON Schema (gated by `enable_json_schema`) |
| AsyncAPI (`asyncapi`) | `asyncapi` | `asyncapi` | Detected & classified (`is_supported=False`) | `unsupported_format` |
| GraphQL SDL | `graphql_sdl` | `graphql` | Detected cleanly (`is_supported=False`) | `unsupported_format` |
| Postman Collection v2.x | `postman_collection` | `postman` | Detected cleanly (`is_supported=False`) | `unsupported_format` |
| Insomnia Export | `insomnia_export` | `insomnia` | Detected cleanly (`is_supported=False`) | `unsupported_format` |
| RAML (`#%RAML`) / API Blueprint (`FORMAT: 1A`) | `raml` / `api_blueprint` | `raml` / `api_blueprint` | Detected cleanly (`is_supported=False`) | `unsupported_format` |
| HTML Swagger UI / Non-spec payloads | N/A | N/A | Rejected on retrieval MIME/content check | `unsupported_content_type` (`RetrievalStatus`) |
