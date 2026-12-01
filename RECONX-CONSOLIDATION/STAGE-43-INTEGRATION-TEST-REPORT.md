# STAGE 43 — Integration Test Report

**Verified Cross-Stage Suite (`task-4801`):**  
`tests/database/test_migrations.py`, `test_core_modules.py`, `test_zero_coverage_modules.py`, `test_stage5_parameters.py`, `test_stage7_provenance.py`, `test_stage22_topology.py`, `test_stage34_api_intelligence.py`, `test_stage38*.py`, `test_stage39*.py`, `test_stage40*.py`, `test_stage41*.py`, `test_stage42*.py`, `test_stage43*.py`.

- **Result:** **`181 passed, 0 failed in 101.71s (0:01:41)`**
- **Alembic & CLI Live Checks (`task-4801`):**
  - `alembic current` -> **`p400_34 (head)`**
  - `./reconx dedup --help` -> all `18` subcommands displayed cleanly
  - `./reconx dedup profiles --json-out` -> `5` profiles + `52` parameter stats (`38` booleans / `14` non-booleans)
- **Live Copy DB Cross-Stage Reconciliation (`task-4815`):**
  - Executed `full_ecosystem_reconcile` against copy of live `reconx.db`: scanned **`665`** real records across Stages 7–42 (`39` exact merged, `87` structured merged, `516` candidates generated, `2` failed normalizations isolated, `0` errors).
