# STAGE 49 — Known Limitations

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PASS`  

---

1. **Local AI Daemon (`ollama`) Absent on Host:** Native `ollama` inference was not run on live weights; deterministic fallback, loopback detection, prompt-injection shield & pluggable runner contracts verified.
2. **Missing Compiled External Recon Binaries on Host:** `subfinder`, `dnsx`, Go `httpx`, `nmap`, `katana`, `ffuf`, `gobuster`, etc. are not installed in this container (`--help` inspected for installed `chromium`, `google-chrome`, `curl`, `git`, `.venv/bin/httpx`). Missing binaries are handled via safe Stage 42 degraded/synthesis paths without fabrication.
3. **Dashboard V2 Interactive Browser Click Session:** Verified DOM parity, `38`-tool catalog parity, and `node --check` JS syntax (`exit 0`); live authenticated Chromium UI clicking session was not executed (`PARTIAL`).
4. **Legacy `test_stage8_workflows.py` & `8` Pre-Existing Baseline Failures:** Remain pre-existing outside Stage 49 scope cleanly.
