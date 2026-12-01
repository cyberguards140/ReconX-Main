# ReconX Stage 36 — Query-String Intelligence Report

## 1. Capabilities Implemented (`src/reconx/core/api_parameters/query_string.py`)

1. **Order-Preserving Decomposition**: `QueryStringAnalyzer.analyze_url` parses pairs sequentially and records exact zero-based `occurrence_position` in `QueryStringStructure`.
2. **Separator Preservation (`&` vs `;`)**: Splits query strings on `re.split(r"(&|;)", raw_query)` so legacy semicolon delimiters (`;semi=yes`), ampersand delimiters (`&page=1`), and mixed delimiters within a single URL each preserve exact `separator_used` without corrupting adjacent key masking.
3. **Empty vs Missing Value Distinction**: Tracks `has_empty_value=True` both for `key=` and valueless flags (`flag`), separating presence from value content.
4. **Bounded Per-Document Extraction**: Caps parsed pairs per document via `ParameterConfig.max_occurrences_per_document` (default `5000`) and parameter count per endpoint via `max_parameters_per_endpoint` (default `250`).
5. **Structured Key Notations (`detect_notation_and_structural_path`)**:
   - `plain` (`page` -> `page`)
   - `array_brackets` (`items[]` -> `items[]`, structural type `ARRAY`)
   - `bracket_nested` (`filter[status]` -> `filter.status`, `a[b][c]` -> `a.b.c`)
   - `dot_nested` (`user.id` -> `user.id`)
6. **Conservative Inference**: URL query presence never fabricates `EXPLICITLY_REQUIRED`; requiredness remains `ParameterRequiredness.UNKNOWN` unless corroborated by an authoritative OpenAPI/Swagger document or HTML form attribute.
7. **FK-Linked Persistence**: Every `QueryStringStructure` resolves its canonical `param_key_id` in `ApiParameterService.build_inventory` before writing to `api_param_query_structures`.
