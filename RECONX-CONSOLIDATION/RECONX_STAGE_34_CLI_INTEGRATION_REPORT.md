# ReconX Stage 34 — CLI Integration & Command Reference

## 1. Overview
The Stage 34 command-line interface is exposed under `reconx api-intel` (with hidden aliases `reconx api-endpoints` and `reconx api-discovery`) built using Typer and Rich.

## 2. Command Reference

### `reconx api-intel profiles`
Lists all five operational execution profiles in a Rich cyan-bordered table.

### `reconx api-intel discover <target> [OPTIONS]`
Executes API discovery, normalization, method inference, and service grouping.
- Arguments: `target` (Seed URL, domain, or API base).
- Options:
  - `-p, --profile`: Profile preset (default: `comprehensive_api_intelligence`).
  - `-m, --max-endpoints`: Maximum endpoints (default: `2000`).
  - `--method-inference/--no-method-inference`: Toggle method inference (default: ON).
  - `--grouping/--no-grouping`: Toggle logical service grouping (default: ON).
  - `--validate/--no-validate`: Toggle safe read-only network reachability (default: OFF).
  - `--validation-timeout`: Timeout in seconds for safe validation probes (default: `3.0`).
  - `--js-endpoints/--no-js-endpoints`: Ingest Stage 33 JS endpoints (default: ON).
  - `--crawl-urls/--no-crawl-urls`: Ingest Stage 25 crawler URLs (default: ON).
  - `--historical-urls/--no-historical-urls`: Ingest Stage 27 archive URLs (default: ON).
  - `--http-intel/--no-http-intel`: Ingest Stage 24 HTTP response data (default: ON).
  - `--allow-private-ips/--no-allow-private-ips`: Anti-SSRF private IP override (default: OFF).

### `reconx api-intel list-sessions`
Displays tabular summary of all stored API intelligence sessions.

### `reconx api-intel show <session_id> [--limit N]`
Displays detailed session inventory, endpoint methods, canonical paths, categories, versions, resource nouns, and authentication indicators.

### `reconx api-intel groups <session_id>`
Displays clustered API service groups, origins, version prefixes, resource controllers, and authentication ratios.

### `reconx api-intel diff <session_id_1> <session_id_2>`
Calculates and displays differential additions, deprecations, method variations, and new parameters.

### `reconx api-intel export <session_id> [--format FORMAT] [--output PATH]`
Exports session data in `json`, `jsonl`, `csv`, `markdown`, `html`, or `openapi` format.
