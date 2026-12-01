# ReconX Stage 36 — Database & Migration Report

## 1. Alembic Migration `p400_27` (`migrations/versions/p400_27_stage36_api_parameter_intelligence.py`)

- **Revision**: `p400_27` (`down_revision = "p400_26"`)
- **Live Database State**: Applied cleanly to `/data/home/Downloads/ReconX/reconx.db` (`alembic current == p400_27 (head)`, `899` total SQLite tables, preserving all prior Stages 1–35 data).
- **Pre-existing Collision Avoidance**: Added dedicated `api_param_*` tables without colliding with existing legacy `*param*` tables (`api_endpoint_parameters`, `api_schema_parameters`, `historical_query_parameters`, `js_endpoint_parameters`, `web_parameters`, etc.).

## 2. Normalized Tables (`13` Tables)

1. `api_param_sessions` (`session_id` PK)
2. `api_param_records` (`param_key_id` PK, `session_id` FK ON DELETE CASCADE; 7 indexes)
3. `api_param_occurrences` (`occurrence_id` PK, `param_key_id` FK ON DELETE CASCADE; 3 indexes)
4. `api_param_sources` (`source_id` PK, `session_id` FK ON DELETE CASCADE)
5. `api_param_query_structures` (`qs_id` PK, `param_key_id` & `session_id` FK ON DELETE CASCADE)
6. `api_param_body_properties` (`prop_id` PK, `param_key_id` & `session_id` FK ON DELETE CASCADE)
7. `api_param_header_cookies` (`hc_id` PK, `param_key_id` & `session_id` FK ON DELETE CASCADE)
8. `api_param_graphql_params` (`gql_param_id` PK, `param_key_id` & `session_id` FK ON DELETE CASCADE)
9. `api_param_correlations` (`correlation_id` PK, `session_id` FK ON DELETE CASCADE)
10. `api_param_shared_groups` (`group_id` PK, `session_id` FK ON DELETE CASCADE)
11. `api_param_conflicts` (`conflict_id` PK, `session_id` FK ON DELETE CASCADE)
12. `api_param_snapshots` (`snapshot_id` PK, `session_id` FK ON DELETE CASCADE)
13. `api_param_changes` (`change_id` PK)

## 3. Lifecycle & Performance Optimizations

- Full upgrade/downgrade/upgrade tested both on an isolated copy of `reconx.db` AND via `tests/database/test_migrations.py` (`base -> p400_27 -> base -> p400_27` PASSED).
- `ApiParameterRepository` (`persistence.py`) uses batched bulk SQLAlchemy `insert()` calls and explicit child cleanup per `session_id`, verified under `PRAGMA foreign_keys=ON`.
