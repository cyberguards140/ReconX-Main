# ReconX Stage 36 — Request-Body Parameter Intelligence Report

## 1. Hierarchical Body Extraction (`src/reconx/core/api_parameters/body_extractor.py`)

`BodyPropertyExtractor` walks JSON Schema / OpenAPI 3.x / Swagger 2.0 schemas, standalone JSON payload examples, and XML documents safely while preserving exact parent-child hierarchies (`BodyPropertyRecord`):

1. **Nested Dot & Array Notation**: Preserves exact paths such as `user.email`, `user.address.city`, and `items[].sku` with tracked `array_depth` (`0`, `1`, ...).
2. **Schema Composition Support**:
   - `allOf`: Walks all branches carrying inherited `required` sets forward (`composition_origin="allOf"`, `REQUIRED_BY_INHERITANCE`).
   - `oneOf` / `anyOf`: Walks branches retaining union `composition_origin` without falsely inflating requiredness.
   - `$ref`: Dereferences internal `#/...` schemas using Stage 35's `BoundedRefResolver`, tracking `ref_chain` tuples to halt circular `$ref` loops safely.
   - `additionalProperties` (dict schema): Emits both an explicit `<additionalProperties>` `ParameterRecord` (`structural_path="...<*>"`) and `BodyPropertyRecord(is_additional_properties=True)` so DB foreign-key links and searches remain consistent.
3. **XML Safety (`defusedxml`)**: `extract_from_safe_xml` parses XML elements and attributes (`Order.@id`, `Order.Customer.Email`) via `defusedxml.ElementTree`, neutralizing XXE and XML bomb vectors.
4. **Resource Bounds**: Respects `max_structural_path_depth` (`16` default, range `2..64`) and `max_parameters_per_endpoint` (`250` default).
