# ReconX Stage 35 — Handover & Inputs Ready for Stage 36

**Status**: Stage 35 complete; Stage 36 NOT begun (per scope boundary).

## 1. Authoritative Stage 35 Interfaces Available to Downstream Stages

1. **Python Service API**: `reconx.core.api_schema.service.api_schema_service` (`ApiSchemaService`):
   - `get_session(session_id) -> Optional[ApiSchemaSession]`
   - `get_operations(session_id, ...)` -> yields `NormalizedOperation` objects containing typed `NormalizedParameter` (`name`, `location`, `required`, `schema_type`, `schema_format`, `enum_values`, `pattern`, `is_sensitive_name`, redacted default) and `NormalizedRequestBody` (`content_type`, `required_fields`, `property_names`, `schema_summary`).
   - `get_components(session_id)` & `get_security_schemes(session_id)`.
2. **Normalized SQLite Schema (`p400_26`)**:
   - `api_schema_operations`, `api_schema_parameters`, `api_schema_request_bodies`, `api_schema_responses`, `api_schema_components`, `api_schema_security_schemes`, `api_schema_correlations`.
3. **REST API Endpoints**:
   - `GET /api/v1/api-schema/sessions/{session_id}/operations`
   - `GET /api/v1/api-schema/sessions/{session_id}/components`
   - `GET /api/v1/api-schema/sessions/{session_id}/coverage`
4. **CLI Outputs**:
   - `reconx api-schema operations <session_id> --json-out`
   - `reconx api-schema export <session_id> --format json`

## 2. Relevance for Parameter & Request Intelligence (Stage 36+)

Stage 36 parameter intelligence can consume documented path/query/header/cookie/body parameter types, constraints (`pattern`, `enum_values`, `required`), and documented-vs-observed `parameter_discrepancies` from `api_schema_correlations` directly via SQLite or `api_schema_service`.
