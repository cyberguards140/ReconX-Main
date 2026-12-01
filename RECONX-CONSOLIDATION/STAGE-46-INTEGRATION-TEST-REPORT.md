# STAGE 46 — Integration Test Report

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Cross-Stage & Live-Copy Verification

- **Cross-Stage Suite (`task-5609`):** `test_stage5_parameters.py`, `test_stage7_provenance.py`, `test_stage22_topology.py`, `test_stage27_archive.py`, `test_stage43*.py`..`test_stage46*.py`, `test_remediation_verification.py`, `tests/database/test_migrations.py` -> **`128 passed, 0 failed in 96.94s`**.
- **Live `reconx.db` Copy Verification (`task-5604`):** Unified loader projected `40` distinct canonical nodes / `1,085` Stage 7 relationships (`bounded_edges=600`, `web_edges=355`, `valid=True`, GraphML `267,306` bytes).
