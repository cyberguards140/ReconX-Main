# ReconX Stage 34 — Complete Parameter Catalogue & Controls

## 1. Overview
The Stage 34 parameter registry defines all operational parameters governing API endpoint intelligence, ensuring 100% parameter coverage across the CLI, REST API, configuration profiles, and GUI controls.

## 2. Parameter Definitions
| Name | Type | Control | Default | CLI Flag | Description |
|---|---|---|---|---|---|
| `enable_method_inference` | Boolean | `toggle` | `true` | `--method-inference/--no-method-inference` | Heuristic HTTP method inference |
| `enable_grouping` | Boolean | `toggle` | `true` | `--grouping/--no-grouping` | Cluster endpoints into service groups |
| `enable_validation` | Boolean | `toggle` | `false` | `--validate/--no-validate` | Safe read-only (GET/HEAD) network reachability probing |
| `include_js_endpoints` | Boolean | `toggle` | `true` | `--js-endpoints/--no-js-endpoints` | Ingest Stage 33 JavaScript endpoint extractions |
| `include_crawl_urls` | Boolean | `toggle` | `true` | `--crawl-urls/--no-crawl-urls` | Ingest Stage 25 crawler URLs |
| `include_historical_urls` | Boolean | `toggle` | `true` | `--historical-urls/--no-historical-urls` | Ingest Stage 27 archive historical URLs |
| `include_http_intel` | Boolean | `toggle` | `true` | `--http-intel/--no-http-intel` | Ingest Stage 24 HTTP response data |
| `allow_private_ips` | Boolean | `toggle` | `false` | `--allow-private-ips/--no-allow-private-ips` | Anti-SSRF override for RFC1918 / loopback IPs |
| `max_endpoints` | Integer | `number` | `2000` | `--max-endpoints` | Maximum endpoints to discover and process |
| `validation_timeout` | Decimal | `number` | `3.0` | `--validation-timeout` | Timeout in seconds for safe validation probes |

## 3. Universal GUI Parity Rule Verification
Every single boolean parameter possesses an explicit ON/OFF toggle in the GUI and CLI, satisfying the core architectural parity requirement.
