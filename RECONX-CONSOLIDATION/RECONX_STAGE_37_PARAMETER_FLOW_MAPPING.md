# ReconX Stage 37 — Parameter Flow Mapping Report

## 1. Bridging Stage 33 Call Sites & Stage 36 Parameter Inventory
`CommunicationRelationshipMatcher` constructs `FrontendParameterFlowRecord` rows (`app_comm_parameter_flows` table) linking frontend `app_id`, `asset_id`, `call_site_id`, and Stage 37 `relationship_id` to Stage 36 canonical `ParameterRecord` definitions (`api_param_service`):
- Matches cleaned endpoint paths (`/v1/users`) to Stage 36 `ParameterRecord.endpoint_path`.
- Carries `param_key_id`, `param_name`, `location`, `structural_path`, `declared_type`, `requiredness`, `sensitivity_label`, and `source_evidence` (`is_redacted=True`).
- Additionally harvests Stage 33 / call-site `parameter_names` not yet documented in Stage 36 as lightweight redacted `QUERY` flow records (`confidence=0.65`, `source_evidence=cs.evidence_state.value`).

## 2. Query & Inspection Surfaces
- Service: `app_comm_service.get_parameter_flows(session_id, app_id=..., endpoint=..., param_name=..., location=..., sensitivity=...)`
- CLI: `reconx app-comm flows <session_id> --endpoint ... --param ... --sensitivity ...`
- REST API: `GET /api/v1/app-communication/sessions/{session_id}/flows`
- Dashboard V2: `#stage37CommSection` -> **Param Flows** sub-tab.
- Stage 22 Graph: `CALL_SITE_PASSES_PARAM` links `API_CALL_SITE` -> `API_PARAMETER` nodes (`bounded [:250]`).
