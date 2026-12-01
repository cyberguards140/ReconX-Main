# STAGE 49 — Layered Configuration Precedence

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PASS`  

---

`resolve_workflow_config` enforces exact precedence: `builtin_default < template < saved_user_config < workflow_config < step_override < runtime_override`. Tracks `ConfigOrigin` (`omitted`, `inherited`, `default`, `explicit_on`, `explicit_off`, `explicit_value`, `invalid`) and enforces that `explicit_off` is never overwritten by inherited `ON` while all `5` `MANDATORY_STAGE49_GUARDS` remain locked ON.
