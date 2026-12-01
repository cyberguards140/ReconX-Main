# ReconX Stage 37 — Data Model & Provenance Specification

**Module:** `src/reconx/core/app_communication/models.py` (`475` lines)

## 1. Canonical Entities (`BaseModel`)
1. `ApplicationIdentity`: `app_id`, `name`, `origin` (scheme+IDN host+port), `host`, `port`, `base_url`, `environment`, `source_stage`.
2. `PageIdentity`: `page_id`, `app_id`, `original_url`, `normalized_url`, `page_path`, `classification`, `title`, `discovery_source`, `referenced_assets`.
3. `FrontendAssetIdentity`: `asset_id`, `app_id`, `page_ids`, `original_url`, `normalized_url`, `asset_type`, `content_hash`, `framework`, `chunk_type`, `sourcemap_url`, `hosting_classification`, `is_third_party`.
4. `FrontendApiClientRecord`: `client_id`, `app_id`, `asset_id`, `library`, `client_name`, `configured_base_url`, `default_header_names` (names only, never values), `default_content_type`, `evidence_state`, `source_location`, `source_line`, `is_redacted=True`.
5. `FrontendApiCallSiteRecord`: `call_site_id`, `app_id`, `asset_id`, `client_id`, `library`, `static_pattern`, `raw_expression_redacted`, `referenced_endpoint`, `http_method`, `resolution_classification`, `confidence`, `evidence_state`, `source_location`, `source_line`, `parameter_names`.
6. `ApplicationCommunicationRelationship`: `relationship_id`, `session_id`, `app_id`, `page_id`, `asset_id`, `client_id`, `call_site_id`, `endpoint_id`, `endpoint_url`, `endpoint_host`, `endpoint_path`, `http_method`, `api_group`, `spec_operation_id`, `classification`, `protocol`, `direction`, `service_category`, `evidence_state`, `relationship_state`, `is_third_party`, `confidence`, `rules_applied`, `supporting_evidence`, `conflicting_evidence`, `algorithm_version="3.7.0"`.
7. `ApplicationApiGroupAssociation`: `assoc_id`, `app_id`, `api_group_name`, `backend_host`, `base_url`, `service_category`, `protocol`, `is_third_party`, `endpoint_count`, `relationship_count`, `evidence_state`, `confidence`.
8. `FrontendParameterFlowRecord`: `flow_id`, `relationship_id`, `app_id`, `asset_id`, `call_site_id`, `endpoint_path`, `param_key_id`, `param_name`, `location`, `structural_path`, `declared_type`, `requiredness`, `sensitivity_label`, `source_evidence`, `confidence`, `is_redacted=True`.
9. `UnmatchedOrOrphanRecord`: `item_id`, `kind` (`UnmatchedKind`), `app_id`, `asset_id`, `endpoint_id`, `subject`, `http_method`, `possible_explanation` (`PossibleExplanation`), `evidence_state`.
10. `CommunicationSnapshot`, `CommunicationChangeRecord`, `CommunicationDiffReport`: Immutable SHA-256 snapshot digest & delta ledger.
11. `AppCommConfig` & `AppCommSession`: Tri-state config + `resolved_flags` + full session artifact container.

## 2. Provenance & State Enums
- `EvidenceState` (`8` states): `static_reference_discovered`, `client_config_discovered`, `spec_relationship_documented`, `http_communication_observed`, `historical_communication_observed`, `imported_evidence`, `inferred_relationship`, `unverified_relationship`.
- `RelationshipClassification` (`10` classes): `exact_static_reference`, `exact_base_url_resolution`, `strong_normalized_match`, `specification_correlated_match`, `http_observed_match`, `partial_path_match`, `dynamic_reference`, `host_only_relationship`, `ambiguous_relationship`, `unmatched_reference`.
- `RelationshipState` (`5` states): `active`, `ambiguous`, `unmatched`, `historical_only`, `inferred`.
