# STAGE 42 — Complete Ecosystem Tool Inventory

**Stage:** Stage 42 — External Tool Health, Compatibility, Version & Update Intelligence  
**Inventory Authority:** [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/catalogue.py) federated over Stage 4 [registry.py](file:///data/home/Downloads/ReconX/src/reconx/core/tools/registry.py), Stage 23 [inventory.py](file:///data/home/Downloads/ReconX/src/reconx/core/network_config/inventory.py), and Stage 40/41 External Provider Registries.

---

## 1. Unified Inventory Totals (72 Entries Observed on Canonical Host)

Stage 42 preserves `len(tool_registry.list_tools()) == 23` and builds a unified, non-competing `ToolInventoryCatalogue` view across every tool, utility, built-in engine, retired entry, and external API provider in ReconX:

| Classification Axis | Breakdown Observed (`quick_local_health`) |
|---|---:|
| **Total Unified Entries** | **72** |
| External Recon Binaries (`external_binary`) | 23 |
| External Intelligence Providers (`external_provider`, Stages 40/41) | 35 |
| Supporting Utilities (`supporting_utility`: `python3`, `git`, `curl`, `node`) | 4 |
| Python CLI Utilities (`python_cli`: `alembic`) | 1 |
| Native Built-in Capabilities (`native_builtin`: `native_banner`, `native_service`, `native_socket`, `native_tls`) | 4 |
| Policy-Retired Entries (`retired_tool`: `nuclei`, `nikto`, `wpscan`, `searchsploit`, `vulners`) | 5 |

### Category Breakdown (72 Entries)

| Category | Count |
|---|---:|
| `external_provider` | 37 |
| `port_scanning` | 7 |
| `supporting_utility` | 6 |
| `domain_discovery` | 5 |
| `tls_certificate` | 5 |
| `content_discovery` | 4 |
| `http_web` | 1 |
| `crawling_url` | 1 |
| `dns_intelligence` | 1 |
| `js_frontend` | 1 |
| `service_identification` | 1 |
| `tech_fingerprinting` | 1 |
| `repository_metadata` | 1 |
| `reporting_evidence` | 1 |

---

## 2. Live Host Observed Executables & Native Builtins (`11` Installed/Active)

| `tool_id` | Display Name | Type | Version | Resolved Path | Overall Health |
|---|---|---|---:|---|---|
| `alembic` | Alembic Schema Migrator | `python_cli` | `1.20.1` | `/data/home/.venv/bin/alembic` | `healthy` |
| `curl` | cURL Transfer Utility | `supporting_utility` | `8.14.1` | `/usr/bin/curl` | `healthy` |
| `git` | Git VCS | `supporting_utility` | `2.47.3` | `/usr/bin/git` | `healthy` |
| `httpx` | HTTPX | `external_binary` | `null` | `/data/home/.venv/bin/httpx` | **`incompatible_version`** (Python `httpx` CLI mismatch) |
| `native_banner` | ReconX Banner & Version Intelligence | `native_builtin` | `3.0.0` | `python:internal` | `healthy` |
| `native_service` | ReconX Native Service Recognizer | `native_builtin` | `3.0.0` | `python:internal` | `healthy` |
| `native_socket` | ReconX Native Socket Prober | `native_builtin` | `3.0.0` | `python:internal` | `healthy` |
| `native_tls` | ReconX Native TLS Collector | `native_builtin` | `3.0.0` | `python:internal` | `healthy` |
| `node` | Node.js Runtime (UI/JS Linting) | `supporting_utility` | `20.19.2` | `/usr/bin/node` | **`unsupported_version`** (Stage 41 `end_of_life`) |
| `openssl` | OpenSSL Cryptographic CLI | `external_binary` | `3.5.7` | `/usr/bin/openssl` | `healthy` (`compatible_untested_recent`) |
| `python3` | Python 3 Runtime | `supporting_utility` | `3.13.5` | `/usr/bin/python3.13` | `healthy` |

---

## 3. Non-Healthy / Missing / Retired Status Summary

- **`missing` (`21`):** Optional external reconnaissance binaries not currently installed on this container (`subfinder`, `dnsx`, `naabu`, `nmap`, `masscan`, `gobuster`, `ffuf`, `katana`, `gau`, `waybackurls`, `amass`, `assetfinder`, `findomain`, `chaos-client`, `theharvester`, `shodan`, `sslscan`, `rustscan`, `zgrab2`, `testssl`, `dig`/other unpresent binaries).
- **`auth_required` (`11`) / `disabled_by_user` (`5`):** External Stage 40 providers separated honestly between missing credentials (`auth_required`, e.g., `shodan`) vs user-disabled vs broken.
- **`disabled_by_policy` (`5`):** `nuclei`, `nikto`, `wpscan`, `searchsploit`, `vulners` (non-vulnerability pure-reconnaissance policy preserved cleanly).
