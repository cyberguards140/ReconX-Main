# STAGE 50 — Tool Version & Health Audit

**Stage:** Stage 50 — Complete ReconX Integration, CLI/API/Dashboard V2 Parity, End-to-End Regression & Final Platform Certification  
**Audit Area:** Stage 42 Diagnostic Checks, Ambiguous Binary Detection & Python vs Go `httpx` Distinction  
**Date:** 2026-12-01  
**Certification Status:** `PARTIAL`  

---

## 1. Certification Summary

| Field | Observed Value |
|---|---|
| Area | Stage 42 Diagnostic Checks, Ambiguous Binary Detection & Python vs Go `httpx` Distinction |
| Status | `PARTIAL` |
| Verification Method | Executed `ToolHealthService.run_health_audit(profile='quick_local_health')`, `./reconx doctor`, and host `shutil.which` sweep |
| Git HEAD | `f16880d` |
| Alembic Schema Head | `p400_40` (`1055` tables, `5039` indexes) |

## 2. Relevant Paths

- `src/reconx/core/tool_health/`
- `src/reconx/cli/doctor.py`
- `src/reconx/core/tools/discovery.py`

## 3. Commands Executed

- `./reconx doctor`
- `PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit/test_stage42_tool_health.py tests/unit/test_stage50_platform_certification.py -v`

## 4. Test Evidence & Observed Results

- **Stage 42 Audit Scope:** Evaluates `72` platform inventory records (CLI scanners, host utilities, Python libraries, and `external_provider` entries), storing session telemetry across `th_*` tables.
- **`./reconx doctor` Observed Output:** `27 passed, 0 failed, 19 warnings (Total: 46)`.
- **Ambiguity & Conflict Guards:** Correctly distinguishes `/data/home/.venv/bin/httpx` (Python CLI library) from ProjectDiscovery Go `httpx` binary (reports Go `httpx` as `installed=False` rather than misidentifying Python httpx!), and flags multiple `node` paths (`/usr/bin/node`, `/usr/local/bin/node`) cleanly.
- **No Auto-Update Policy Verified:** `attempt_auto_update(...)` raises security block enforcing manual operator upgrades.

## 5. Known Limitations

- Status is `PARTIAL` on live native scanner binary execution because `subfinder`, `dnsx`, Go `httpx`, `nmap`, `gobuster`, `katana`, `ffuf`, `gau`, `amass`, `masscan`, `naabu`, `sslscan`, `tesseract`, and `ollama` binaries are not installed in host `PATH`.

## 6. Remaining Remediation

- Install desired Go/system scanner binaries on deployment hosts when native binary sweeps are needed.
