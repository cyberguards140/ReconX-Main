# STAGE 49 — Checkpointing, Retries & Restart Recovery

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PASS`  

---

`_run_waves` writes sequential `wf49_checkpoints` rows storing `completed_step_ids`, `pending_step_ids`, `failed_step_ids`, accumulated outputs & evidence IDs. `resume_execution` restores cleanly across process restarts (`orch1` -> `orch2`), re-validates scope, skips completed steps without re-executing them, honors `allow_retry_billable_external=False`, and confirms cooperative cancellations only when active waves terminate cleanly.
