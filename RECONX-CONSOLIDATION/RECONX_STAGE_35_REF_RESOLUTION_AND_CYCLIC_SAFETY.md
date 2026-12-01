# ReconX Stage 35 — `$ref` Resolution & Cyclic Safety Report

## 1. RFC 6901 JSON Pointer & Classification Model

Implemented in `src/reconx/core/api_schema/ref_resolver.py` (`BoundedRefResolver`, `classify_ref_kind`, `resolve_json_pointer`):
- Properly unescapes `%`-encodings and RFC 6901 tokens (`~1` -> `/`, `~0` -> `~`).
- Classifies every encountered `$ref` into `RefKind`: `internal` (`#` / `#/...`), `external_http` (`http://` / `https://`), `external_file` (relative filesystem paths), `fragment_only`, or `invalid`.

## 2. Safety Guards & Explicit Resolution States

1. **Zero Automatic External Fetch**: External HTTP and file `$ref` strings are **never** automatically retrieved or read from disk. They are recorded cleanly with `RefResolutionStatus.UNRESOLVED_EXTERNAL_BLOCKED` so analysts see what the schema depends on without triggering SSRF or local file disclosure.
2. **Cycle Detection**: Maintains an immutable pointer traversal chain (`chain: Tuple[str, ...]`) during recursive traversal and `resolve_object`. Repeated traversal along a cycle returns `RefResolutionStatus.CIRCULAR` without infinite recursion.
3. **Bounded Depth & Expansions**: Enforces configurable `max_ref_depth` (default `16`) and `max_ref_expansions` (default `5000`), recording `DEPTH_EXCEEDED` / `NODE_LIMIT_EXCEEDED` cleanly.
4. **Missing Targets**: Missing internal pointers yield `RefResolutionStatus.UNRESOLVED_MISSING` with exact pointer path diagnostics surfaced in `SpecValidator` and `reconx api-schema refs --unresolved-only`.
5. **Toggle Compliance**: Setting `enable_internal_ref_resolution=False` skips dereferencing cleanly while cataloging every `$ref` location.
