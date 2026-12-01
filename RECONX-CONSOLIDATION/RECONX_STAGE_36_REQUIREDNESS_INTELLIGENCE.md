# ReconX Stage 36 — Requiredness Intelligence Report

## 1. Explicit vs Inferred Requiredness Separation (`ParameterRequiredness`)

Stage 36 strictly distinguishes documented schema guarantees from heuristic observations:

1. **`explicitly_required`**: Directly marked `required: true` on OpenAPI/Swagger parameter objects, directly listed in an inline schema's own `required: [...]` array, declared with non-nullable GraphQL `!` (without default value), or carrying HTML form `required=True`.
2. **`explicitly_optional`**: Documented parameter or schema property with `required: false` / omitted from `required: [...]`, or GraphQL variable with default or nullable type.
3. **`required_by_inheritance`**: Required field inherited across `allOf` branches or resolved `$ref` component schemas (`user.email` in `UserProfile.allOf`, `items[].sku` in `Item`). Direct required keys on a parent object (`user`) remain `explicitly_required` even when their value schema uses `$ref`.
4. **`inferred_required`**: Path parameter placeholders (`{user_id}`, `:id`) inherent to routing structure.
5. **`unknown`**: Observed query-string parameters, JS client properties, headers, cookies, and archive URL parameters where missing `required` specs cannot prove mandatory server validation.

When `enable_requiredness_inference=False`, inferred rules are suppressed to `unknown`. Disagreeing requiredness across sources raises `ParameterConflictKind.REQUIREDNESS_CONFLICT`.
