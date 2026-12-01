"""
ReconX Stage 35 — Pydantic V2 Models, Enumerations & Tri-State Configuration Contracts
for OpenAPI / Swagger / JSON Schema Discovery & Intelligence.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import hashlib
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class SpecFormatFamily(str, Enum):
    """High-level specification family."""

    OPENAPI = "openapi"
    SWAGGER = "swagger"
    JSON_SCHEMA = "json_schema"
    ASYNCAPI = "asyncapi"
    GRAPHQL = "graphql"
    POSTMAN = "postman"
    INSOMNIA = "insomnia"
    RAML = "raml"
    API_BLUEPRINT = "api_blueprint"
    UNKNOWN = "unknown"


class SpecFormat(str, Enum):
    """Normalized specification format & exact family classification."""

    OPENAPI_3_0 = "openapi_3_0"
    OPENAPI_3_1 = "openapi_3_1"
    OPENAPI_3_2 = "openapi_3_2"
    SWAGGER_2_0 = "swagger_2_0"
    JSON_SCHEMA_DRAFT_04 = "json_schema_draft_04"
    JSON_SCHEMA_DRAFT_06 = "json_schema_draft_06"
    JSON_SCHEMA_DRAFT_07 = "json_schema_draft_07"
    JSON_SCHEMA_DRAFT_2019_09 = "json_schema_draft_2019_09"
    JSON_SCHEMA_DRAFT_2020_12 = "json_schema_draft_2020_12"
    JSON_SCHEMA_UNKNOWN = "json_schema_unknown"
    # Detected-but-unsupported external formats (never silently treated as valid)
    ASYNCAPI = "asyncapi"
    GRAPHQL_SDL = "graphql_sdl"
    POSTMAN_COLLECTION = "postman_collection"
    INSOMNIA_EXPORT = "insomnia_export"
    RAML = "raml"
    API_BLUEPRINT = "api_blueprint"
    UNKNOWN = "unknown"


class RepresentationFormat(str, Enum):
    """Serialization syntax of the specification document."""

    JSON = "json"
    YAML = "yaml"
    SDL = "sdl"
    UNKNOWN = "unknown"


class SpecValidationStatus(str, Enum):
    """Explicit validation state preventing silent conflation of failures vs absence."""

    VALID = "valid"
    VALID_WITH_WARNINGS = "valid_with_warnings"
    PARTIALLY_PARSED = "partially_parsed"
    INVALID = "invalid"
    UNSUPPORTED_VERSION = "unsupported_version"
    UNSUPPORTED_FORMAT = "unsupported_format"
    IMPORT_FAILED = "import_failed"
    RETRIEVAL_FAILED = "retrieval_failed"
    NOT_VALIDATED = "not_validated"


class ValidationSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class RefKind(str, Enum):
    INTERNAL = "internal"
    EXTERNAL_HTTP = "external_http"
    EXTERNAL_FILE = "external_file"
    FRAGMENT_ONLY = "fragment_only"
    INVALID = "invalid"


class RefResolutionStatus(str, Enum):
    RESOLVED = "resolved"
    UNRESOLVED_MISSING = "unresolved_missing"
    UNRESOLVED_EXTERNAL_BLOCKED = "unresolved_external_blocked"
    CIRCULAR = "circular"
    DEPTH_EXCEEDED = "depth_exceeded"
    NODE_LIMIT_EXCEEDED = "node_limit_exceeded"
    INVALID_POINTER = "invalid_pointer"


class CorrelationClassification(str, Enum):
    EXACT_MATCH = "exact_match"
    STRONG_NORMALIZED_MATCH = "strong_normalized_match"
    PATH_TEMPLATE_MATCH = "path_template_match"
    HOST_BASE_PATH_MATCH = "host_base_path_match"
    METHOD_MISMATCH = "method_mismatch"
    PARTIAL_MATCH = "partial_match"
    AMBIGUOUS_MATCH = "ambiguous_match"
    DOCUMENTED_ONLY = "documented_only"
    UNDOCUMENTED_ENDPOINT = "undocumented_endpoint"


class SchemaChangeType(str, Enum):
    ADDED = "added"
    REMOVED = "removed"
    MODIFIED = "modified"
    DEPRECATED = "deprecated"


class SchemaChangeImpact(str, Enum):
    BREAKING_CANDIDATE = "breaking_candidate"
    NON_BREAKING_CANDIDATE = "non_breaking_candidate"
    UNKNOWN_IMPACT = "unknown_impact"


class SchemaChangeCategory(str, Enum):
    OPERATION = "operation"
    PARAMETER = "parameter"
    REQUEST_BODY = "request_body"
    RESPONSE = "response"
    SECURITY = "security"
    SERVER = "server"
    COMPONENT = "component"
    VERSION = "version"
    EXTERNAL_REF = "external_ref"


class SourceKind(str, Enum):
    FILE = "file"
    URL = "url"
    STAGE34 = "stage34"
    STAGE33 = "stage33"
    STAGE25 = "stage25"
    STAGE30 = "stage30"
    STAGE27 = "stage27"
    STAGE24 = "stage24"
    INLINE = "inline"
    EVIDENCE = "evidence"


class RetrievalStatus(str, Enum):
    DISCOVERED = "discovered"
    IMPORTED = "imported"
    FETCHED = "fetched"
    SKIPPED_PASSIVE = "skipped_passive"
    SKIPPED_SCOPE = "skipped_scope"
    BLOCKED_SSRF = "blocked_ssrf"
    BLOCKED_REDIRECT = "blocked_redirect"
    SIZE_EXCEEDED = "size_exceeded"
    UNSUPPORTED_CONTENT_TYPE = "unsupported_content_type"
    NOT_FOUND = "not_found"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ConfigValueSource(str, Enum):
    """Distinguishes unprovided vs explicitly OFF vs explicitly ON vs profile default."""

    NOT_PROVIDED = "not_provided"
    EXPLICITLY_OFF = "explicitly_off"
    EXPLICITLY_ON = "explicitly_on"
    INHERITED_DEFAULT = "inherited_default"


class ResolvedFlag(BaseModel):
    model_config = ConfigDict(extra="ignore")

    param_id: str
    value: bool
    source: ConfigValueSource


class SpecValidationIssue(BaseModel):
    model_config = ConfigDict(extra="ignore")

    severity: ValidationSeverity
    code: str
    message: str
    pointer: Optional[str] = None
    section: Optional[str] = None


class NormalizedServer(BaseModel):
    model_config = ConfigDict(extra="ignore")

    server_id: str = Field(default_factory=lambda: f"srv-{uuid.uuid4().hex[:12]}")
    url: str
    description: Optional[str] = None
    resolved_base_url: Optional[str] = None
    variables: Dict[str, Any] = Field(default_factory=dict)
    is_relative: bool = False


class NormalizedExternalDocs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    url: str
    description: Optional[str] = None


class NormalizedSecurityRequirement(BaseModel):
    model_config = ConfigDict(extra="ignore")

    scheme_name: str
    scopes: List[str] = Field(default_factory=list)


class NormalizedParameter(BaseModel):
    model_config = ConfigDict(extra="ignore")

    param_id: str = Field(default_factory=lambda: f"prm-{uuid.uuid4().hex[:12]}")
    name: str
    location: str  # path, query, header, cookie
    required: bool = False
    deprecated: bool = False
    schema_type: Optional[str] = None
    schema_format: Optional[str] = None
    enum_values: List[Any] = Field(default_factory=list)
    default_value_redacted: Optional[str] = None
    pattern: Optional[str] = None
    description: Optional[str] = None
    schema_ref: Optional[str] = None
    is_sensitive_name: bool = False


class NormalizedRequestBody(BaseModel):
    model_config = ConfigDict(extra="ignore")

    body_id: str = Field(default_factory=lambda: f"body-{uuid.uuid4().hex[:12]}")
    content_type: str
    required: bool = False
    schema_ref: Optional[str] = None
    schema_type: Optional[str] = None
    required_fields: List[str] = Field(default_factory=list)
    property_names: List[str] = Field(default_factory=list)
    field_count: int = 0
    schema_summary: Dict[str, Any] = Field(default_factory=dict)
    description: Optional[str] = None


class NormalizedResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    resp_id: str = Field(default_factory=lambda: f"rsp-{uuid.uuid4().hex[:12]}")
    status_code: str
    content_type: Optional[str] = None
    description: Optional[str] = None
    schema_ref: Optional[str] = None
    schema_summary: Dict[str, Any] = Field(default_factory=dict)
    headers: List[str] = Field(default_factory=list)


class NormalizedSecurityScheme(BaseModel):
    model_config = ConfigDict(extra="ignore")

    scheme_id: str = Field(default_factory=lambda: f"sec-{uuid.uuid4().hex[:12]}")
    scheme_name: str
    scheme_type: str  # apiKey, http, oauth2, openIdConnect, mutualTLS
    http_scheme: Optional[str] = None
    bearer_format: Optional[str] = None
    api_key_name: Optional[str] = None
    api_key_in: Optional[str] = None
    flows: Dict[str, Any] = Field(default_factory=dict)
    open_id_connect_url: Optional[str] = None
    scopes: List[str] = Field(default_factory=list)
    is_global: bool = False
    description: Optional[str] = None


class NormalizedComponent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    component_id: str = Field(default_factory=lambda: f"cmp-{uuid.uuid4().hex[:12]}")
    component_kind: str  # schema, parameter, response, requestBody, header, etc.
    name: str
    json_pointer: str
    schema_type: Optional[str] = None
    required_fields: List[str] = Field(default_factory=list)
    properties: Dict[str, Any] = Field(default_factory=dict)
    composition_kind: Optional[str] = None  # allOf, anyOf, oneOf, not
    referenced_count: int = 0
    description: Optional[str] = None


class NormalizedRefRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    ref_id: str = Field(default_factory=lambda: f"ref-{uuid.uuid4().hex[:12]}")
    source_pointer: str
    raw_ref: str
    ref_kind: RefKind
    resolution_status: RefResolutionStatus
    target_pointer: Optional[str] = None
    target_component_name: Optional[str] = None
    detail: Optional[str] = None


class NormalizedOperation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    op_id: str = Field(default_factory=lambda: f"op-{uuid.uuid4().hex[:12]}")
    spec_id: str = ""
    session_id: str = ""
    operation_id: Optional[str] = None
    path: str
    normalized_path: str
    http_method: str
    base_url: Optional[str] = None
    summary: Optional[str] = None
    description: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    deprecated: bool = False
    consumes: List[str] = Field(default_factory=list)
    produces: List[str] = Field(default_factory=list)
    parameters: List[NormalizedParameter] = Field(default_factory=list)
    request_bodies: List[NormalizedRequestBody] = Field(default_factory=list)
    responses: List[NormalizedResponse] = Field(default_factory=list)
    security_requirements: List[NormalizedSecurityRequirement] = Field(default_factory=list)
    security_inherited_from_global: bool = False
    external_docs: Optional[NormalizedExternalDocs] = None
    servers: List[NormalizedServer] = Field(default_factory=list)
    correlation_status: str = "uncorrelated"
    source_order: int = 0


class SourceRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    source_id: str = Field(default_factory=lambda: f"src-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    source_type: SourceKind
    source_ref: str
    status: RetrievalStatus
    http_status: Optional[int] = None
    content_type: Optional[str] = None
    byte_size: Optional[int] = None
    error_message: Optional[str] = None
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class NormalizedSpecDocument(BaseModel):
    model_config = ConfigDict(extra="ignore")

    spec_id: str = Field(default_factory=lambda: f"spec-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    target: str
    format_family: SpecFormatFamily = SpecFormatFamily.UNKNOWN
    declared_version: Optional[str] = None
    detected_format: SpecFormat = SpecFormat.UNKNOWN
    representation: RepresentationFormat = RepresentationFormat.UNKNOWN
    source_kind: SourceKind = SourceKind.INLINE
    source_location: str = "inline"
    canonical_url: Optional[str] = None
    content_sha256: str = ""
    title: Optional[str] = None
    api_version: Optional[str] = None
    description: Optional[str] = None
    terms_of_service: Optional[str] = None
    contact: Dict[str, Any] = Field(default_factory=dict)
    license_info: Dict[str, Any] = Field(default_factory=dict)
    validation_status: SpecValidationStatus = SpecValidationStatus.NOT_VALIDATED
    is_supported: bool = True
    is_partial: bool = False
    servers: List[NormalizedServer] = Field(default_factory=list)
    tags: List[Dict[str, Any]] = Field(default_factory=list)
    global_security: List[NormalizedSecurityRequirement] = Field(default_factory=list)
    security_schemes: List[NormalizedSecurityScheme] = Field(default_factory=list)
    operations: List[NormalizedOperation] = Field(default_factory=list)
    components: List[NormalizedComponent] = Field(default_factory=list)
    references: List[NormalizedRefRecord] = Field(default_factory=list)
    external_docs: Optional[NormalizedExternalDocs] = None
    validation_issues: List[SpecValidationIssue] = Field(default_factory=list)
    swagger_legacy_metadata: Dict[str, Any] = Field(default_factory=dict)
    json_schema_metadata: Dict[str, Any] = Field(default_factory=dict)
    unparsed_sections: List[str] = Field(default_factory=list)
    redacted_secrets_count: int = 0
    raw_redacted_text: str = ""
    parsed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def operation_count(self) -> int:
        return len(self.operations)

    @property
    def parameter_count(self) -> int:
        return sum(len(op.parameters) for op in self.operations)

    @property
    def unresolved_ref_count(self) -> int:
        return sum(1 for r in self.references if r.resolution_status != RefResolutionStatus.RESOLVED)


class CorrelationRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    correlation_id: str = Field(default_factory=lambda: f"cor-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    spec_id: Optional[str] = None
    op_id: Optional[str] = None
    endpoint_id: Optional[str] = None
    classification: CorrelationClassification
    confidence: float = 0.0
    match_reasons: List[str] = Field(default_factory=list)
    spec_path: Optional[str] = None
    spec_method: Optional[str] = None
    endpoint_path: Optional[str] = None
    endpoint_method: Optional[str] = None
    auth_discrepancy: bool = False
    parameter_discrepancies: List[str] = Field(default_factory=list)
    frontend_assets: List[str] = Field(default_factory=list)
    candidate_matches: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CorrelationCoverageSummary(BaseModel):
    model_config = ConfigDict(extra="ignore")

    total_documented_operations: int = 0
    total_observed_endpoints: int = 0
    documented_and_observed_count: int = 0
    documented_only_count: int = 0
    undocumented_observed_count: int = 0
    ambiguous_match_count: int = 0
    method_mismatch_count: int = 0
    auth_discrepancy_count: int = 0
    unparsed_spec_count: int = 0
    coverage_ratio: float = 0.0
    documentation_absent: bool = False
    stale_spec_candidates: List[str] = Field(default_factory=list)
    duplicate_spec_hashes: List[str] = Field(default_factory=list)


class SchemaSnapshot(BaseModel):
    model_config = ConfigDict(extra="ignore")

    snapshot_id: str = Field(default_factory=lambda: f"snap-{uuid.uuid4().hex[:12]}")
    spec_id: str
    content_sha256: str
    canonical_key: str
    declared_version: Optional[str] = None
    operation_count: int = 0
    raw_redacted_text: str = ""
    normalized_digest: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SchemaChangeRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    change_id: str = Field(default_factory=lambda: f"chg-{uuid.uuid4().hex[:12]}")
    baseline_snapshot_id: str
    current_snapshot_id: str
    spec_key: str
    category: SchemaChangeCategory
    change_type: SchemaChangeType
    impact: SchemaChangeImpact
    subject_path: str
    before_summary: Optional[str] = None
    after_summary: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SchemaDiffReport(BaseModel):
    model_config = ConfigDict(extra="ignore")

    baseline_snapshot_id: str
    current_snapshot_id: str
    spec_key: str
    total_changes: int = 0
    added_count: int = 0
    removed_count: int = 0
    modified_count: int = 0
    deprecated_count: int = 0
    breaking_candidate_count: int = 0
    non_breaking_candidate_count: int = 0
    changes: List[SchemaChangeRecord] = Field(default_factory=list)
    computed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApiSchemaConfig(BaseModel):
    """Tri-state-aware Stage 35 operational configuration."""

    model_config = ConfigDict(extra="ignore")

    profile: str = "passive_local"
    # Boolean parameters intentionally default to None until resolved with profile/defaults
    enable_discovery: Optional[bool] = None
    enable_retrieval: Optional[bool] = None
    enable_candidate_probing: Optional[bool] = None
    enable_local_import: Optional[bool] = None
    enable_yaml_parsing: Optional[bool] = None
    enable_swagger2: Optional[bool] = None
    enable_openapi31: Optional[bool] = None
    enable_openapi32: Optional[bool] = None
    enable_json_schema: Optional[bool] = None
    enable_internal_ref_resolution: Optional[bool] = None
    enable_external_ref_resolution: Optional[bool] = None
    enable_validation: Optional[bool] = None
    enable_stage34_correlation: Optional[bool] = None
    enable_stage33_asset_linking: Optional[bool] = None
    enable_graph_projection: Optional[bool] = None
    enable_snapshot_history: Optional[bool] = None
    enable_diffing: Optional[bool] = None
    enable_secret_redaction: Optional[bool] = None
    allow_private_network: Optional[bool] = None
    follow_redirects: Optional[bool] = None
    include_external_servers: Optional[bool] = None
    # Typed scalar bounds
    max_spec_size_bytes: int = Field(default=5 * 1024 * 1024, ge=1024, le=50 * 1024 * 1024)
    max_yaml_depth: int = Field(default=32, ge=4, le=128)
    max_yaml_nodes: int = Field(default=50000, ge=100, le=500000)
    max_ref_depth: int = Field(default=16, ge=1, le=64)
    max_ref_expansions: int = Field(default=5000, ge=10, le=100000)
    max_candidate_paths: int = Field(default=25, ge=0, le=200)
    max_redirects: int = Field(default=3, ge=0, le=10)
    request_timeout_seconds: float = Field(default=10.0, ge=1.0, le=60.0)
    max_concurrency: int = Field(default=4, ge=1, le=20)
    candidate_paths: List[str] = Field(default_factory=list)
    allowed_domains: List[str] = Field(default_factory=list)
    authorized_lab_cidrs: List[str] = Field(default_factory=list)
    base_import_dir: Optional[str] = None
    resolved_flags: Dict[str, ResolvedFlag] = Field(default_factory=dict)


class ApiSchemaSession(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str = Field(default_factory=lambda: f"schsess-{hashlib.sha256(uuid.uuid4().bytes).hexdigest()[:12]}")
    target: str
    profile: str = "passive_local"
    status: str = "completed"
    specs: List[NormalizedSpecDocument] = Field(default_factory=list)
    sources: List[SourceRecord] = Field(default_factory=list)
    correlations: List[CorrelationRecord] = Field(default_factory=list)
    coverage: CorrelationCoverageSummary = Field(default_factory=CorrelationCoverageSummary)
    snapshots: List[SchemaSnapshot] = Field(default_factory=list)
    config: ApiSchemaConfig = Field(default_factory=ApiSchemaConfig)
    warnings: List[str] = Field(default_factory=list)
    cancelled: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def summary_counts(self) -> Dict[str, int]:
        return {
            "specs_discovered": len(self.specs),
            "specs_parsed": sum(1 for s in self.specs if s.validation_status not in (SpecValidationStatus.IMPORT_FAILED, SpecValidationStatus.RETRIEVAL_FAILED)),
            "specs_valid": sum(1 for s in self.specs if s.validation_status in (SpecValidationStatus.VALID, SpecValidationStatus.VALID_WITH_WARNINGS)),
            "total_operations": sum(len(s.operations) for s in self.specs),
            "total_parameters": sum(s.parameter_count for s in self.specs),
            "total_components": sum(len(s.components) for s in self.specs),
            "total_security_schemes": sum(len(s.security_schemes) for s in self.specs),
            "total_references": sum(len(s.references) for s in self.specs),
            "unresolved_references": sum(s.unresolved_ref_count for s in self.specs),
            "matched_operations": self.coverage.documented_and_observed_count,
            "undocumented_endpoints": self.coverage.undocumented_observed_count,
            "documented_only_operations": self.coverage.documented_only_count,
        }
