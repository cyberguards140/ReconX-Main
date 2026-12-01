# ReconX Stage 35 — Swagger 2.0 Compatibility & Normalization Report

## 1. Architecture Alignment

Swagger 2.0 JSON and YAML documents are handled by `SpecParserEngine._normalize_swagger2` (`src/reconx/core/api_schema/parsers.py`), controlled by explicit boolean `enable_swagger2`.

## 2. Structural Mapping Without Source Data Loss

| Swagger 2.0 Construct | Normalized Stage 35 Representation | Source Preservation |
|---|---|---|
| `host`, `basePath`, `schemes` | Synthesized `NormalizedServer` entries (`{scheme}://{host}{basePath}`) + operation `normalized_path` combining `basePath` | Stored verbatim inside `spec.swagger_legacy_metadata` |
| `consumes` / `produces` | Inherited at operation level unless overridden on individual operations | Preserved in `swagger_legacy_metadata` and `op.consumes`/`op.produces` |
| `in: body` parameters | Normalized into `NormalizedRequestBody` entries across effective `consumes` media types (`application/json` fallback) | Schema ref and `required_fields` preserved |
| `in: formData` parameters | Aggregated into form `NormalizedRequestBody` (`application/x-www-form-urlencoded` / `multipart/form-data`) AND indexed as `NormalizedParameter` | Full field name and `required` fidelity |
| `definitions`, `parameters`, `responses` | Indexed as `NormalizedComponent` entries (`schema`, `parameter`, `response`) at `#/definitions/*` | JSON pointers intact |
| `securityDefinitions` (`basic`, `apiKey`, `oauth2`) | Normalized to `NormalizedSecurityScheme` (`basic` -> `http` / `http_scheme="basic"`, `oauth2` flows with `authorizationUrl`/`tokenUrl`/`scopes`) | Original scheme metadata preserved |
| Operation responses + headers | Normalized to `NormalizedResponse` using effective `produces` media types and resolved `$ref` schema summaries | Status codes & header names intact |
