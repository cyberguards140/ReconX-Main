# ReconX Stage 36 — GraphQL Parameter Intelligence Report

## 1. Static Extraction Without Introspection (`graphql_params.py`)

`JsAndGraphQLParamExtractor.extract_graphql_from_document` parses GraphQL documents discovered via Stage 33 `JsGraphQLReference.raw_document_snippet` or raw JS/GraphQL inputs strictly statically—never sending GraphQL `__schema` introspection queries or executing mutations/queries.

### Extracted Entities (`GraphQLParamRecord` & `api_param_graphql_params`)
1. **Operation Variables (`GRAPHQL_VARIABLE`)**:
   - Pattern: `(query|mutation|subscription) <OpName>($var: Type = default, ...)`
   - Captures `operation_type`, `operation_name`, `param_name`, `declared_type`, `has_default`, `is_required` (`True` when `!`-suffixed and `default` absent), redacted default, `source_script_url`, and `source_line`.
   - Structural path format: `<OpName>.$<var>` (e.g. `UpdateCart.$cartId`).
2. **Field Selection Arguments (`GRAPHQL_ARGUMENT`)**:
   - Pattern: `fieldName(arg: value, ...)`
   - Captures `operation_type="field"`, `operation_name=fieldName`, `param_name=arg`, structural path `<fieldName>.<arg>`, and redacted argument literals (`<dynamic_runtime>` or `[REDACTED]`).
3. **Toggle Support**: Controlled via `enable_graphql_extraction` (`--graphql-params / --no-graphql-params`).
