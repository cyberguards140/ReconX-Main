# STAGE 49 — Repository Takeover & Section 2 Dependency Audit

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Repository State & Baseline Findings

- **Git Branch:** `main`
- **Preceding Head:** `p400_39` (Stage 48 Visual Intelligence verified & intact before Stage 49 edits).
- **Pre-Existing Baseline Issues Recorded (Not Silently Hidden):**
  1. `tests/unit/test_stage8_workflows.py` fails collection with `ModuleNotFoundError: No module named 'reconx.core.workflow.queue'` (missing legacy module imported by Stage 8 test file).
  2. `tests/unit/test_cli_comprehensive.py` & `test_reconx_cli_comprehensive.py` have `2` failing tests each (`crawl` CLI args & missing `JsAnalysisSession.sourcemaps_discovered`).
  3. Host OS lacks compiled Go/C recon binaries (`subfinder`, `dnsx`, Go `httpx`, `nmap`, `katana`, `ffuf`, `gobuster`, `amass`, `tesseract`, `ollama`); installed executables on host are `chromium`, `google-chrome`, `curl`, `git`, `sqlite3`, `python3`, and `.venv/bin/httpx` (Python HTTP CLI).
  4. `get_coverage_audit()` previously counted only external CLI `_schemas` (`23`) while omitting lazy `_subsystem_schemas` (`14`), and `CSVExporter`/`PDFGenerator` lacked formula/XML escaping.

## 2. Mandatory Dependency Matrix (Section 2)

| Dependency | Verification Status | Actual Module / Entry Point | DB / Model Deps | CLI / API / UI Integration | Test & Execution Notes |
|---|---|---|---|---|---|
| **Stage 4** (Tool Registry/Health) | `PARTIALLY VERIFIED` | `reconx.core.tools.registry` | File/health dicts | `/api/v1/tools` | `tool_registry.list_tools()` passes; `test_tool_registry_installed_status` fails on missing host `nmap` |
| **Stage 5** (Universal Param Registry) | `VERIFIED` | `reconx.core.parameters.registry` | JSON config store | CLI/API/`TOOL_PARAMETER_CATALOG` | `test_stage5_parameters.py` passed (`total_registered_tools=23`) |
| **Stage 6** (Execution Framework) | `VERIFIED` | `reconx.core.execution.service` | `ExecutionManifest`, `data/evidence/` | `reconx execution` / `/api/v1/executions` | Verified safe subprocess execution + SHA-256 evidence |
| **Stage 7** (Intel Models/Provenance) | `VERIFIED` | `reconx.core.intelligence.pipeline` | `assets`, `attack_surface_evidence_links` | `reconx evidence` / `/api/v1/intelligence` | `100` links synced on copy DB |
| **Stage 8** (Orchestration/Schedule) | `PARTIALLY VERIFIED` | `reconx.core.workflow.{coordinator,planner}` | `workflow_runs`, `execution_checkpoints` | `reconx workflow` / `/api/v1/workflows` | Coordinator/Planner operational; `test_stage8_workflows.py` uncollectable (`workflow.queue` missing) |
| **Stages 9–17** (Domain/DNS/IP/TLS) | `VERIFIED` | `reconx.core.{domain,subdomains,dns,certificates}` | `assets`, `tls_observations` | Domain/Subdomain/DNS/Cert routes & CLI | Verified in `task-6476` |
| **Stages 18–23** (Net/Ports/Topology) | `PARTIALLY VERIFIED` | `reconx.core.{network_config,topology}` | `ports`, `services` | CLI/API | Registry missing host `nmap` binary causes `test_stage23_parameters` nmap check failure |
| **Stages 24–31** (HTTP/Crawl/Web Apps) | `VERIFIED` | `reconx.core.{http,crawler,content,app_structure}` | `web_endpoints` (`259` rows) | CLI/API | Verified except pre-existing `test_cli_crawl_commands` signature failure |
| **Stages 32–37** (JS/API/Schemas/Comm) | `VERIFIED` | `reconx.core.{api_intelligence,api_parameters,api_schema,app_communication}` | `js_inventory_assets`, `api_*` | CLI/API/`#view-findings` | `test_stage37_*` passed (`test_cli_js_commands` fails on missing attr) |
| **Stage 38** (Tech Fingerprinting) | `VERIFIED` | `reconx.core.tech_intel` | `tech_intel_*` | `reconx tech-intel` | Operational |
| **Stage 39** (WAF/CDN/Hosting) | `VERIFIED` | `reconx.core.infra_intel` | `infra_intel_*` | `reconx infra-intel` | Operational |
| **Stage 40** (External Intel Hub) | `VERIFIED` | `reconx.core.external_intel` | `ext_*` | `reconx external-intel` | Passed in `task-6471` |
| **Stage 41** (Tech Lifecycle) | `VERIFIED` | `reconx.core.tech_lifecycle` | `tl_*` | `reconx tech-lifecycle` | Passed in `task-6471` |
| **Stage 42** (Tool Health/Compat) | `VERIFIED` | `reconx.core.tool_health` | `th_*` | `#tab-toolhealth`, `reconx tool-health` | Passed in `task-6471` |
| **Stage 43** (Universal Dedup) | `VERIFIED` | `reconx.core.deduplication` | `dedup_*` | `#tab-dedup`, `reconx dedup` | Passed in `task-6471` |
| **Stage 44** (Cross Correlation) | `VERIFIED` | `reconx.core.correlation` | `corr_*` | `#tab-correlation`, `reconx correlation` | Passed in `task-6471` |
| **Stage 45** (Historical Evolution) | `VERIFIED` | `reconx.core.evolution` | `hist_*` | `#tab-timeline`, `reconx evolution` | Passed in `task-6471` |
| **Stage 46** (Graph Explorer) | `VERIFIED` | `reconx.core.graph_explorer` | `graph_snapshots` | `#tab-graph`, `reconx graph` | Passed in `task-6471` |
| **Stage 47** (Repo & Metadata) | `VERIFIED` | `reconx.core.repo_intel` | `repo_*` (`10` tables) | `#tab-repo`, `reconx repo` | Passed in `task-6471` |
| **Stage 48** (Visual Intelligence) | `VERIFIED` | `reconx.core.visual_intel` | `vis_*` (`10` tables) | `#tab-visual`, `reconx visual` | Passed in `task-6471` & live copy |
| **Existing CLI / API** | `VERIFIED` | `reconx.cli.main`, `reconx.api.main` | FastAPI + Typer | All routers/commands preserved | Extended cleanly without breaking existing routes |
| **Dashboard V2** | `PARTIALLY VERIFIED` | `reconx-dashboard-v2.html` | JS `TOOL_PARAMETER_CATALOG` (`38` tools) | All prior tabs kept + `#tab-workflow` added | `node --check` exit `0` + pytest DOM/catalog verified; live click replay not run |
| **Database & Reporting** | `VERIFIED` | `reconx.reporting`, `alembic` | `p400_40` (`wf49_*`), `reports` | `reconx report`, `/api/v1/stage49/reports` | Copy DB + live DB upgrade verified; CSV/PDF escaping hardened |
