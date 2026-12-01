# STAGE 50 — Complete Tool Argument Inventory

**Stage:** Stage 50 — Complete ReconX Integration, CLI/API/Dashboard V2 Parity, End-to-End Regression & Final Platform Certification  
**Audit Area:** Supported CLI Arguments, Subsystem Flags & Retired Zero-Param Guarantees  
**Date:** 2026-12-01  
**Certification Status:** `PASS`  

---

## 1. Certification Summary

| Field | Observed Value |
|---|---|
| Area | Supported CLI Arguments, Subsystem Flags & Retired Zero-Param Guarantees |
| Status | `PASS` |
| Verification Method | Live audit of `parameter_registry.get_coverage_audit()` and TCP `GET /api/v1/parameters/audit/coverage` |
| Git HEAD | `f16880d` |
| Alembic Schema Head | `p400_40` (`1055` tables, `5039` indexes) |

## 2. Relevant Paths

- `src/reconx/core/parameters/catalogues/`
- `src/reconx/core/parameters/registry.py`

## 3. Commands Executed

- `./reconx parameter coverage`
- `curl http://127.0.0.1:<port>/api/v1/parameters/audit/coverage`

## 4. Test Evidence & Observed Results

- **Totals Observed:** `38` schemas (`23` CLI tools + `15` internal subsystems) = **`1144` total parameters** (`734` boolean switches). External CLI coverage = `96.7%` (`263/272`).
- **Per-Tool Matrix:**
| Tool ID | Display Name | Version | Total | Supported | Booleans | Non-Bool | Unsupported | Coverage |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `subfinder` | Subfinder | 2.16.0 | 30 | 29 | 13 | 17 | 1 | 96.7% |
| `dnsx` | dnsx | 1.3.1 | 40 | 39 | 27 | 13 | 1 | 97.5% |
| `httpx` | httpx | 1.12.0 | 41 | 39 | 26 | 15 | 2 | 95.1% |
| `nmap` | Nmap | 7.94 | 36 | 35 | 21 | 15 | 1 | 97.2% |
| `gobuster` | Gobuster | 3.6 | 27 | 27 | 11 | 16 | 0 | 100.0% |
| `katana` | Katana | 1.7.0 | 36 | 33 | 21 | 15 | 3 | 91.7% |
| `ffuf` | FFUF Fuzzer | 2.1.0 | 26 | 25 | 7 | 19 | 1 | 96.2% |
| `gau` | GetAllUrls (gau) | 2.2.4 | 16 | 16 | 4 | 12 | 0 | 100.0% |
| `nuclei` | Nuclei (Retired) | retired | 0 | 0 | 0 | 0 | 1 | 100.0% |
| `nikto` | Nikto (Retired) | retired | 0 | 0 | 0 | 0 | 1 | 100.0% |
| `searchsploit` | Searchsploit (Retired) | retired | 0 | 0 | 0 | 0 | 1 | 100.0% |
| `vulners` | Vulners (Retired) | retired | 0 | 0 | 0 | 0 | 1 | 100.0% |
| `wpscan` | WPScan (Retired) | retired | 0 | 0 | 0 | 0 | 1 | 100.0% |
| `amass` | OWASP Amass | preview | 4 | 4 | 3 | 1 | 0 | 100.0% |
| `assetfinder` | Assetfinder | preview | 1 | 1 | 1 | 0 | 0 | 100.0% |
| `findomain` | Findomain | preview | 2 | 2 | 2 | 0 | 0 | 100.0% |
| `chaos` | Chaos Client | preview | 2 | 2 | 2 | 0 | 0 | 100.0% |
| `masscan` | Masscan | preview | 2 | 2 | 0 | 2 | 0 | 100.0% |
| `naabu` | Naabu | preview | 3 | 3 | 2 | 1 | 0 | 100.0% |
| `theharvester` | theHarvester | preview | 2 | 2 | 0 | 2 | 0 | 100.0% |
| `shodan` | Shodan CLI | preview | 1 | 1 | 1 | 0 | 0 | 100.0% |
| `sslscan` | SSLScan | preview | 2 | 2 | 2 | 0 | 0 | 100.0% |
| `waybackurls` | Waybackurls | preview | 1 | 1 | 1 | 0 | 0 | 100.0% |
- **Internal Stage 35–49 Subsystems Matrix:**
| Subsystem ID | Display Name | Version | Total | Supported | Booleans | Non-Bool | Unsupported |
|---|---|---|---:|---:|---:|---:|---:|
| `api_parameters` | API Parameter Intelligence | 3.6.0 | 42 | 42 | 31 | 11 | 0 |
| `api_schema` | API Schema Intelligence | 3.5.0 | 34 | 34 | 21 | 13 | 0 |
| `app_communication` | App Communication Mapping | 3.7.0 | 53 | 53 | 34 | 19 | 0 |
| `external_intel` | External Intelligence Provider Enrichment | 4.0.0 | 75 | 75 | 53 | 22 | 0 |
| `infra_intel` | WAF, CDN, Proxy & Hosting Intelligence | 3.9.0 | 63 | 63 | 38 | 25 | 0 |
| `tech_intel` | Technology Fingerprinting Intelligence | 3.8.0 | 63 | 63 | 41 | 22 | 0 |
| `tech_lifecycle` | Technology Lifecycle & Version Intelligence (Stage 41) | 4.1.0 | 52 | 52 | 38 | 14 | 0 |
| `tool_health` | External Tool Health, Compatibility & Update Intelligence (Stage 42) | 4.2.0 | 52 | 52 | 38 | 14 | 0 |
| `deduplication` | Stage 43 Universal Deduplication Engine | 43.1.0 | 52 | 52 | 38 | 14 | 0 |
| `correlation` | Cross-Source Correlation Engine (Stage 44) | 44.1.0 | 67 | 67 | 46 | 21 | 0 |
| `evolution` | Historical Comparison & Evolution Engine (Stage 45) | 45.1.0 | 64 | 64 | 43 | 21 | 0 |
| `graph_explorer` | Attack Surface Graph Explorer (Stage 46) | 46.1.0 | 60 | 60 | 39 | 21 | 0 |
| `repo_intel` | Repository & Metadata Intelligence (Stage 47) | 47.1.0 | 53 | 53 | 38 | 15 | 0 |
| `visual_intel` | Visual & Content Intelligence (Stage 48) | 48.1.0 | 66 | 66 | 40 | 26 | 0 |
| `unified_workflow` | Unified Workflow Orchestrator, AI & Reporting (Stage 49) | 49.1.0 | 76 | 76 | 52 | 24 | 0 |

## 5. Known Limitations

- `14` intentionally unsupported arguments across CLI tools (e.g., interactive shells / unsafe update flags) remain blocked with explicit explanations.

## 6. Remaining Remediation

- None (100% intentional unsupported classification documented).
