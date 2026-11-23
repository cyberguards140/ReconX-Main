# ReconX Stage 34 — Database Schema & Alembic Migration Report

## 1. Migration Overview
- **Revision ID**: `p400_25`
- **Down Revision**: `p400_24` (Stage 33)
- **Status**: Applied & Verified Active (`p400_25 (head)`)
- **Database Engine**: SQLite 3 (WAL mode)
- **Database File**: `/data/home/Downloads/ReconX/ReconX/reconx.db`

## 2. Table Schemas Created

### 1. `api_intelligence_sessions`
| Column | Type | Constraints / Defaults | Description |
|---|---|---|---|
| `session_id` | String(64) | Primary Key | Deterministic session identifier |
| `target` | String(512) | Not Null, Indexed | Seed target or origin |
| `profile` | String(64) | Not Null | Operational configuration profile |
| `status` | String(32) | Default 'completed' | Execution status |
| `total_endpoints` | Integer | Default 0 | Total discovered endpoints |
| `unique_paths` | Integer | Default 0 | Unique canonical paths |
| `total_groups` | Integer | Default 0 | Number of service groups |
| `total_parameters` | Integer | Default 0 | Distinct parameters identified |
| `resolved_count` | Integer | Default 0 | Fully resolved endpoints |
| `parameterized_count` | Integer | Default 0 | Parameterized endpoints |
| `partially_resolved_count` | Integer | Default 0 | Partially dynamic endpoints |
| `validated_count` | Integer | Default 0 | Probed endpoints count |
| `auth_required_count` | Integer | Default 0 | Endpoints requiring auth |
| `created_at` | DateTime(tz=True) | Not Null, Indexed | Session creation timestamp |
| `completed_at` | DateTime(tz=True) | Nullable | Completion timestamp |
| `metadata_json` | Text | Nullable | Supplementary session metadata |

### 2. `api_endpoints`
| Column | Type | Constraints / Defaults | Description |
|---|---|---|---|
| `endpoint_id` | String(64) | Primary Key | Unique endpoint ID |
| `session_id` | String(64) | Not Null, Indexed | Owning session ID |
| `raw_reference` | Text | Not Null | Raw unparsed reference string |
| `canonical_url` | Text | Not Null | Fully qualified canonical URL |
| `canonical_path` | Text | Not Null, Indexed | Normalized path representation |
| `base_url` | String(512) | Nullable | Scheme + host origin |
| `http_method` | String(16) | Default 'GET', Indexed | Primary HTTP method |
| `methods_declared_json` | Text | Nullable | Declared methods JSON array |
| `methods_observed_json` | Text | Nullable | Observed methods JSON array |
| `methods_inferred_json` | Text | Nullable | Inferred methods JSON array |
| `category` | String(64) | Not Null, Indexed | Semantic category enum |
| `style` | String(64) | Not Null | Architectural style enum |
| `api_version` | String(32) | Nullable | Version prefix (v1, v2) |
| `resource_noun` | String(128) | Nullable | Controller resource noun |
| `resolution_status` | String(32) | Not Null | Resolution fidelity enum |
| `scope_boundary` | String(32) | Not Null | In-scope / Internal / External |
| `is_external` | Boolean | Default 0 | External SaaS / CDN flag |
| `host` | String(256) | Nullable | Destination host |
| `auth_required` | Boolean | Default 0 | Authentication requirement |
| `provenance` | String(64) | Nullable | Extraction source origin |
| `confidence` | Float | Default 0.90 | Confidence score |
| `confidence_reason` | Text | Nullable | Explainable confidence details |
| `validation_status` | String(32) | Default 'unvalidated' | Probing result enum |
| `http_status_code` | Integer | Nullable | HTTP response status code |
| `response_time_ms` | Float | Nullable | Round-trip latency in ms |
| `first_seen` | DateTime(tz=True) | Not Null | First discovered timestamp |
| `last_seen` | DateTime(tz=True) | Not Null | Last discovered timestamp |

### 3. `api_endpoint_groups`
| Column | Type | Constraints / Defaults | Description |
|---|---|---|---|
| `group_id` | String(64) | Primary Key | Deterministic group ID |
| `session_id` | String(64) | Not Null, Indexed | Owning session ID |
| `base_url` | String(512) | Nullable | Base origin URL |
| `version_prefix` | String(32) | Nullable | Version marker |
| `resource_noun` | String(128) | Not Null, Indexed | Controller noun |
| `style` | String(64) | Not Null | Architectural style |
| `total_endpoints` | Integer | Default 0 | Total endpoints in group |
| `methods_present_json` | Text | Nullable | Methods JSON array |
| `parameters_count` | Integer | Default 0 | Total parameters in group |
| `auth_percentage` | Float | Default 0.0 | Auth requirement ratio |

### 4. `api_endpoint_parameters`
| Column | Type | Constraints / Defaults | Description |
|---|---|---|---|
| `param_id` | String(64) | Primary Key | Unique parameter ID |
| `endpoint_id` | String(64) | Not Null, Indexed | Parent endpoint ID |
| `param_name` | String(256) | Not Null, Indexed | Parameter name |
| `param_location` | String(32) | Not Null | Location (query, path, body) |
| `data_type` | String(32) | Default 'string' | Inferred data type |
| `required` | Boolean | Default 0 | Required flag |
| `example_value` | Text | Nullable | Example sanitized value |
| `description` | Text | Nullable | Field description |

### 5. `api_endpoint_diffs`
| Column | Type | Constraints / Defaults | Description |
|---|---|---|---|
| `diff_id` | String(64) | Primary Key | Unique diff ID |
| `session_id_1` | String(64) | Not Null, Indexed | Baseline session ID |
| `session_id_2` | String(64) | Not Null, Indexed | Current session ID |
| `new_endpoints_json` | Text | Nullable | Added endpoints JSON list |
| `removed_endpoints_json` | Text | Nullable | Removed endpoints JSON list |
| `modified_methods_json` | Text | Nullable | Method changes JSON map |
| `new_parameters_json` | Text | Nullable | New parameters JSON map |
| `version_changes_json` | Text | Nullable | Version changes JSON map |
| `computed_at` | DateTime(tz=True) | Not Null | Calculation timestamp |
