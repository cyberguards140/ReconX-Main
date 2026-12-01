# ReconX Stage 35 — Local File Import & Filesystem Security Report

## 1. Path Containment & Traversal Defense

`validate_local_import_path` (`src/reconx/core/api_schema/security.py`):
- Rejects empty strings and NUL bytes (`\x00`).
- Resolves symlinks and relative segments (`resolve(strict=False)`) BEFORE validating confinement.
- When `base_import_dir` (`--base-dir`) is provided, strictly verifies `resolved.relative_to(base_resolved)`—raising `PermissionError` (`HTTP 403` in API, CLI exit code `2`) on `..` traversal OR symlinks pointing outside the confining directory.
- Verifies target is an existing regular file (no directories, FIFOs, devices) and enforces `stat().st_size <= max_spec_size_bytes` prior to reading into memory.

## 2. Parsing & Redaction Pipeline on Local Imports

- Controlled by explicit boolean `enable_local_import` (can be turned OFF via `--no-local-import` or UI toggle).
- Imported text immediately passes `BoundedParseError` size/depth/node limits (`json` or `yaml.SafeLoader`) and `redact_spec_secrets` prior to normalization, snapshotting, and SQLite storage.
