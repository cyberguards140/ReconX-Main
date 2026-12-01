# STAGE 49 — Local AI Provider Detection & Endpoints

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PARTIAL`  

---

`LocalAiProviderManager.detect_status` checks `shutil.which('ollama')`, reads Stage 7 `ai_providers`/`ai_models`, and probes loopback HTTP endpoints (`http://127.0.0.1:11434/api/tags`, `timeout=1.5s`, `trust_env=False`) without auto-downloading weights and blocking cloud endpoints unless consented. Host `ollama` binary/daemon is absent (`PARTIAL`); provider detection, cloud block, deterministic fallback & pluggable `local_runner` are verified (`PASS`).
