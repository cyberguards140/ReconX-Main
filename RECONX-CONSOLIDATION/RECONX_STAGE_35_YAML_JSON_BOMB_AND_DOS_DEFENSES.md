# ReconX Stage 35 — YAML/JSON Bomb & DoS Defenses Report

Implemented in `src/reconx/core/api_schema/security.py`:
1. **Pre-Parse Byte Budget (`check_spec_size`)**: Rejects payloads exceeding `max_spec_size_bytes` (default `5 MiB`, hard ceiling `50 MiB`) before any JSON/YAML parser allocates an AST.
2. **YAML Safe Tag & Object Execution Defense**: Uses `_BoundedSafeLoader(yaml.SafeLoader)` and explicitly rejects `!python`, `!ruby`, `!js`, or custom constructor tags before stream parsing (`BoundedParseError`).
3. **Billion-Laughs / Anchor Amplification Guard (`safe_load_yaml_bounded`)**:
   - Inspects anchor (`&name`) vs alias (`*name`) frequency prior to composition (`max_alias_expansions=200`, ratio guard `aliases > anchors * 10` when `anchors >= 5`).
   - Walks YAML parse events counting depth (`max_yaml_depth=32`) and event nodes (`max_yaml_nodes=50,000`).
4. **Post-Parse Iterative Tree Bound (`_assert_bounded_tree`)**: Iteratively (non-recursively, avoiding Python `RecursionError`) checks post-parse nesting depth and expanded node count across both JSON (`safe_load_json_bounded`) and YAML trees.
5. **Streaming HTTP Size Ceiling (`SafeSpecRetriever.fetch_url`)**: Counts bytes incrementally during `resp.aiter_bytes()`, aborting immediately upon exceeding `max_spec_size_bytes`.
6. **Cyclic `$ref` & Recursion Guard (`BoundedRefResolver`)**: Tracks `chain` tuples + `max_ref_depth=16` + `max_ref_expansions=5000` cleanly.
