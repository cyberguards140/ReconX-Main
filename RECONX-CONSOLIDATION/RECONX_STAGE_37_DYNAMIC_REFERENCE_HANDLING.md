# ReconX Stage 37 — Dynamic Reference Handling Report

## 1. Classification Taxonomy (`DynamicReferenceClassification`)
`classify_dynamic_expression(raw_arg, const_map, max_depth)` inspects JS call-site expressions statically without `eval()` or code execution:
- `fully_resolved_static`: Quoted string literals, template strings with no `${...}` placeholders, template/concatenation expressions where all referenced identifiers exist in `const_map`, or bare constants found in `const_map`.
- `dynamic_known_prefix`: Expressions such as `` `/v1/reports/${reportId}` `` or `"/v1/items/" + itemId` retaining a static non-root prefix with `{identifier}` placeholder substitution.
- `partially_resolved`: Partial prefix/suffix structures where resolution cannot establish an API path prefix.
- `dynamic_unknown_target`: Unresolvable runtime variable/object expressions (`raw_arg` preserved safely & bounded).
- `unresolved`: Empty or unparseable expressions.

## 2. Safeguards & Honesty Guarantees
- Concatenation splits are bounded by `max_expression_depth` (default `12`, range `1–64`).
- Dynamic calls retain `RelationshipClassification.DYNAMIC_REFERENCE` and lowered confidence (`<= 0.68`, or `0.45` if unmatched), and populate `UnmatchedKind.UNMATCHED_FRONTEND_REF` with `PossibleExplanation.DYNAMIC_REFERENCE_UNRESOLVED`.
- Disabling `enable_dynamic_ref_analysis=False` drops non-static call sites cleanly during ingestion.
