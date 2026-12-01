# ReconX Stage 36 — JavaScript Parameter Intelligence Report

## 1. Multi-Source JS Coverage (Stage 33 + Static Stage 36 Supplement)

Stage 36 combines two complementary passive layers without executing any JavaScript code:

1. **Stage 33 AST Consumption (`StageParameterIngestor`)**: Ingests `JsExtractionSession.parameters` (`JsParameterReference`), linking parent endpoints (`normalized_endpoint`, `base_path`, `http_method`, `host`) and preserving `source_script_url` and `source_line`.
2. **Static JS Complement (`JsAndGraphQLParamExtractor.extract_from_js_source`)**:
   - `URLSearchParams` mutations (`.append`, `.set`, `.get`, `.has`, `.delete`)
   - `FormData` mutations (`formData|fd|bodyForm.append/set`) classified as `FORM_FIELD`
   - Template literal URL query strings (`` `/v1/search?term=${dynamicQuery}&lang=en` ``) with limited static `const`/`let`/`var` literal substitution; unresolvable runtime expressions stay `{var}` with `structural_type = UNKNOWN` and `<dynamic_runtime>` summary instead of fabricating values
   - Request option blocks (`fetch`, `axios.*`, `$.ajax`, `http.get/post/put/delete/patch`, `ky.*`) inspecting `params: {...}`, `headers: {...}`, and `data: {...}`
   - Embedded GraphQL operation blocks

All literals and defaults pass through mandatory secret redaction (`redact_parameter_value`). Extraction can be disabled cleanly via `--no-js-params` (`enable_js_parameter_extraction=False`).
