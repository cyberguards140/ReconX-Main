# STAGE 50 — Known Limitations

**Stage:** Stage 50 — Complete ReconX Integration, CLI/API/Dashboard V2 Parity, End-to-End Regression & Final Platform Certification  
**Audit Area:** Honest Documentation of Environment, Credential & Legacy Boundaries  
**Date:** 2026-12-01  
**Certification Status:** `PARTIAL`  

---

## 1. Certification Summary

| Field | Observed Value |
|---|---|
| Area | Honest Documentation of Environment, Credential & Legacy Boundaries |
| Status | `PARTIAL` |
| Verification Method | Observed host inspection, Stage 42 tool health, Stage 49 AI check, and full regression results |
| Git HEAD | `f16880d` |
| Alembic Schema Head | `p400_40` (`1055` tables, `5039` indexes) |

## 2. Relevant Paths

- `src/reconx/core/tool_health/`
- `src/reconx/core/unified_workflow/`
- `tests/`

## 3. Commands Executed

- `./reconx doctor`
- `pytest tests/ --tb=short`

## 4. Test Evidence & Observed Results

1. **Missing Host Security Binaries (`21` external/network scanners):** `subfinder`, `dnsx`, Go `httpx`, `nmap`, `gobuster`, `katana`, `ffuf`, `gau`, `amass`, `assetfinder`, `findomain`, `chaos`, `masscan`, `naabu`, `theharvester`, `shodan`, `sslscan`, `waybackurls` plus retired scanners are absent in host `PATH` (Python fallback resolvers work for DNS/HTTP; `/usr/bin/chromium`, `curl`, `git` are installed).
2. **Optional `ollama` & `tesseract` Daemons Absent:** Stage 48 OCR and Stage 49 local LLM token generation fall back gracefully to deterministic synthesis / visual heuristics until installed.
3. **External Intelligence Credentials Unconfigured:** Third-party API providers (`Stage 40`) require operator API keys to perform live internet enrichment.
4. **Retired Vulnerability Scanners Disabled:** `nuclei`, `nikto`, `searchsploit`, `vulners`, `wpscan` intentionally have `0` active parameters and block execution per pure-recon architecture.
5. **Pre-Existing Historical Test Failures (`8` tests):** `2` `-1` migration tests expecting Stage 7 revisions, `4` pre-Stage 25/26 CLI mock tests, and `2` host-`nmap` presence tests fail in full suite without indicating runtime breakage.
6. **Orphaned Legacy v1 Files (`7` modules):** Present in `src/reconx/core/` (`asm`, `dashboard`, `mitre_mapping`, `api_gateway`, `plugin_manager/loader`, `api/server`), unimported at runtime.

## 5. Known Limitations

- Explicitly documented per Section 27 transparency mandate.

## 6. Remaining Remediation

- Install external scanner binaries / `ollama` / `tesseract` on production workstations as needed.
