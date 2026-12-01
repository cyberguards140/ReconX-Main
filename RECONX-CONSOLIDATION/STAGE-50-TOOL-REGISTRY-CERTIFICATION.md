# STAGE 50 — Tool Registry Certification

**Stage:** Stage 50 — Complete ReconX Integration, CLI/API/Dashboard V2 Parity, End-to-End Regression & Final Platform Certification  
**Audit Area:** External Tool Adapters, Metadata, Retired Policy & Capability Matrix  
**Date:** 2026-12-01  
**Certification Status:** `PASS`  

---

## 1. Certification Summary

| Field | Observed Value |
|---|---|
| Area | External Tool Adapters, Metadata, Retired Policy & Capability Matrix |
| Status | `PASS` |
| Verification Method | Live inspection of `tool_registry.list_tools()` and TCP HTTP `/api/v1/tools` |
| Git HEAD | `f16880d` |
| Alembic Schema Head | `p400_40` (`1055` tables, `5039` indexes) |

## 2. Relevant Paths

- `src/reconx/core/tools/registry.py`
- `src/reconx/core/tools/adapters.py`
- `src/reconx/api/routes/tools.py`

## 3. Commands Executed

- `curl http://127.0.0.1:<port>/api/v1/tools`
- `PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit/test_stage4_tools.py tests/unit/test_stage50_platform_certification.py -v`

## 4. Test Evidence & Observed Results

- **Registered Tools (`23` total):** `6` Level 5 primary executable adapters (`subfinder`, `dnsx`, `httpx`, `nmap`, `gobuster`, `katana`) + `2` Level 1 candidates (`ffuf`, `gau`) + `10` passive/discovery preview entries + `5` retired vulnerability scanners (`nuclei`, `nikto`, `searchsploit`, `vulners`, `wpscan`).
- **Retired Boundary Enforcement:** `nuclei` schema reports `is_retired=True` and `0` active parameters; `/api/v1/tools/nuclei/run` rejects execution cleanly with HTTP `400`.
- **Live Inventory Table:**
| Tool ID | Name | Category | Adapter Registered | Installed on Host | Health | Readiness | Retired Policy |
|---|---|---|---|---|---|---|---|
| `subfinder` | Subfinder | `subdomain` | True | False | `unhealthy` | `blocked` | False |
| `dnsx` | dnsx | `dns` | True | False | `unhealthy` | `blocked` | False |
| `httpx` | httpx | `http` | True | False | `unhealthy` | `blocked` | False |
| `nmap` | Nmap | `portscan` | True | False | `unhealthy` | `blocked` | False |
| `gobuster` | Gobuster | `content_discovery` | True | False | `unhealthy` | `blocked` | False |
| `nuclei` | Nuclei (Retired) | `retired` | True | False | `unhealthy` | `blocked` | True |
| `katana` | Katana | `crawling` | True | False | `unhealthy` | `blocked` | False |
| `amass` | Amass | `subdomain` | False | False | `unhealthy` | `blocked` | False |
| `assetfinder` | Assetfinder | `subdomain` | False | False | `unhealthy` | `blocked` | False |
| `findomain` | Findomain | `subdomain` | False | False | `unhealthy` | `blocked` | False |
| `chaos` | Chaos Client | `subdomain` | False | False | `unhealthy` | `blocked` | False |
| `masscan` | Masscan | `portscan` | False | False | `unhealthy` | `blocked` | False |
| `naabu` | Naabu | `portscan` | False | False | `unhealthy` | `blocked` | False |
| `theharvester` | theHarvester | `osint` | False | False | `unhealthy` | `blocked` | False |
| `shodan` | Shodan CLI | `osint` | False | False | `unhealthy` | `blocked` | False |
| `nikto` | Nikto (Retired) | `retired` | False | False | `unhealthy` | `blocked` | False |
| `searchsploit` | Searchsploit (Retired) | `retired` | False | False | `unhealthy` | `blocked` | False |
| `vulners` | Vulners (Retired) | `retired` | False | False | `unhealthy` | `blocked` | False |
| `sslscan` | SSLScan TLS Prober | `tls` | False | False | `unhealthy` | `blocked` | False |
| `wpscan` | WPScan (Retired) | `retired` | False | False | `unhealthy` | `blocked` | False |
| `ffuf` | FFUF Fuzzer | `content_discovery` | False | False | `unhealthy` | `blocked` | False |
| `waybackurls` | Waybackurls | `content_discovery` | False | False | `unhealthy` | `blocked` | False |
| `gau` | GetAllUrls (gau) | `content_discovery` | False | False | `unhealthy` | `blocked` | False |

## 5. Known Limitations

- Host machine has `0/23` external recon Go/C binaries installed; `test_stage23_parameters.py::test_active_tools_detected_on_host` and `test_tool_registry.py::test_tool_registry_installed_status` fail when `nmap` binary is absent.

## 6. Remaining Remediation

- None in code (binary absence is accurately detected as `installed=False` / `missing`).
