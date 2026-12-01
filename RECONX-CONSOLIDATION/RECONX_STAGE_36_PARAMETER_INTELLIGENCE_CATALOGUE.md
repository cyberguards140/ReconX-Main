# ReconX Stage 36 — Parameter Intelligence Taxonomy Catalogue

## 1. Canonical Taxonomy Dimensions (`src/reconx/core/api_parameters/models.py`)

- **Parameter Locations (`ParameterLocation`)**: `PATH`, `QUERY`, `HEADER`, `COOKIE`, `REQUEST_BODY`, `RESPONSE_BODY`, `FORM_FIELD`, `GRAPHQL_ARGUMENT`, `GRAPHQL_VARIABLE`, `WEBSOCKET_REFERENCE`, `UNKNOWN`.
- **Structural Types (`ParameterStructuralType`)**: `string`, `integer`, `number`, `boolean`, `array`, `object`, `file/binary`, `date`, `date-time`, `uuid`, `URI/URL`, `email`, `enum`, `unknown`.
- **Evidence Types (`ParameterEvidenceType`)**: `explicitly_documented`, `explicitly_referenced_in_js`, `explicitly_present_in_url`, `explicitly_observed_in_http`, `extracted_from_html_form`, `extracted_from_request_body`, `inferred_from_pattern`, `imported_manually`, `historical_only`, `unknown_provenance`.
- **Requiredness (`ParameterRequiredness`)**: `explicitly_required`, `explicitly_optional`, `required_by_inheritance`, `inferred_required`, `inferred_optional`, `unknown`.
- **Sensitivity Labels (`SensitivityLabel`)**: `potentially_sensitive`, `personal_data_candidate`, `authentication_related`, `session_related`, `internal_metadata_candidate`, `no_sensitivity_signal`, `unknown`.
- **Semantic Categories (`SemanticCategory`)**: `pagination`, `sorting`, `filtering`, `search`, `locale_timezone`, `versioning`, `cursor_continuation`, `authentication`, `session`, `identifier`, `custom`, `unknown`.

## 2. Canonical Identity Model

Each canonical parameter is stored as a `ParameterRecord` keyed by:
- `application` & `host`
- `endpoint_path` & `http_method`
- `original_name` & comparison-normalized `normalized_name`
- `structural_path` (e.g. `user.profile.email`, `items[].sku`, `filter.status`)
- `location` & `original_location`
- Multi-source `occurrences: List[ParameterOccurrence]` carrying per-source location, script line numbers, expression context, original encoded key, and redacted value summaries.
