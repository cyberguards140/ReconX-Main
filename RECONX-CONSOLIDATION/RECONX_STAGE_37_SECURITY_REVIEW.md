# ReconX Stage 37 — Security Review

## 1. Threat Model & Mitigations Verified
1. **SSRF / Active Network Triggering**: Stage 37 performs zero network I/O; no HTTP clients, sockets, or DNS lookups exist inside `src/reconx/core/app_communication/`.
2. **XSS in HTML Exports & Dashboard**: `CommunicationExporter.to_html()` applies `html.escape()` to every target, host, path, subject, and group field; Dashboard V2 applies `escapeHtml()` to every table cell and detail drawer value (`<script>alert(1)</script>`, `<img src=x onerror=...>` neutralized).
3. **CSV Formula Injection**: `CommunicationExporter.to_csv()` passes every cell through `sanitize_csv_cell()` prefixing leading `=`, `+`, `-`, `@`, `\t`, `\r` with `'`.
4. **Path Traversal / Arbitrary Write**: CLI `--output` validates paths with `validate_safe_export_path()`, rejecting `\x00` bytes (`ValueError`) and escapes outside `base_dir` (`PermissionError`).
5. **REST API Access Control & Response Hardening**: Every route requires `get_current_user` or `require_operator` (returning `401` unauthenticated when dev bypass is off) and `/export` returns `X-Content-Type-Options: nosniff`.
6. **ReDoS & Memory Exhaustion**: Client body parsing uses linear `_extract_brace_body()` balanced-brace scanning instead of nested regex backtracking; extraction/matching enforce explicit configurable caps (`max_expression_depth`, `max_call_sites_per_asset`, `max_relationships_per_app`, `max_graph_nodes`, `max_graph_edges`).
