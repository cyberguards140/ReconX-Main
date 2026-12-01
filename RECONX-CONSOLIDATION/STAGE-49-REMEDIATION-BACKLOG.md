# STAGE 49 — Post-Certification Remediation Backlog

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PASS`  

---

| ID | Priority | Description | Status |
|---|---|---|---|
| S49-R1 | Low | Install `ollama` + local model weights on host for live daemon LLM summaries | Deferred (deterministic synthesis operational) |
| S49-R2 | Low | Install external Go/apt binaries (`subfinder`, `dnsx`, `nmap`, `httpx`) if full active subprocess scanning desired | Deferred (Stage 42 safely guards missing binaries) |
| S49-R3 | Low | Execute interactive headless Chromium click walkthrough over `#tab-workflow` against running FastAPI server | Deferred (`node --check` + pytest DOM parity passed) |
| S49-R4 | Upstream | Resolve missing `reconx.core.workflow.queue` in legacy `test_stage8_workflows.py` & 8 baseline test failures | Pre-existing out of Stage 49 scope |
