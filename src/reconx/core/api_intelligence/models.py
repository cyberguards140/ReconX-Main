"""ReconX Stage 34 — API Endpoint Intelligence Data Models.

Defines strongly-typed Pydantic V2 schemas for API endpoint intelligence:
canonical endpoints, methods, parameter models, grouping structures,
resolution fidelity, safe read-only validation status, and temporal diffs.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ApiEndpointCategory(str, Enum):
    """Semantic classification of an API endpoint."""
    REST_API = "rest_api"
    GRAPHQL = "graphql"
    RPC_API = "rpc_api"
    WEBSOCKET = "websocket"
    WEBHOOK = "webhook"
    AUTH_ROUTE = "auth_route"
    HEALTH_METRICS = "health_metrics"
    DOCS_SPEC = "docs_spec"
    FILE_TRANSFER = "file_transfer"
    UNKNOWN = "unknown"


class ApiStyle(str, Enum):
    """Architectural style or protocol paradigm."""
    RESTFUL = "restful"
    RPC_JSON = "rpc_json"
    RPC_XML = "rpc_xml"
    GRAPHQL = "graphql"
    GRPC_WEB = "grpc_web"
    WEBSOCKET = "websocket"
    SERVER_SENT_EVENTS = "server_sent_events"
    OPENAPI_SPEC = "openapi_spec"
    UNKNOWN = "unknown"


class MethodDeclaration(str, Enum):
    """Source provenance and certainty of HTTP methods."""
    DECLARED = "declared"      # Explicitly stated in AST/OpenAPI/Swagger spec
    OBSERVED = "observed"      # Directly captured during HTTP/crawl response
    INFERRED = "inferred"      # Deduced from path heuristics or REST conventions
    DEFAULT_SAFE = "default_safe"  # Safe default assumption (GET/HEAD)


class ResolutionFidelity(str, Enum):
    """Fidelity of endpoint URL/path resolution."""
    FULLY_RESOLVED = "fully_resolved"      # Complete literal path/URL without unresolved placeholders
    PARAMETERIZED = "parameterized"        # Valid normalized template (e.g. /users/{id})
    PARTIALLY_RESOLVED = "partially_resolved"  # Partial path with unresolved dynamic segments
    DYNAMIC = "dynamic"                    # Pure runtime computed variable or expression


class ScopeBoundary(str, Enum):
    """Boundary and provenance classification relative to target scope."""
    IN_SCOPE = "in_scope"
    INTERNAL = "internal"
    THIRD_PARTY = "third_party"
    UNVERIFIED = "unverified"


class ValidationStatus(str, Enum):
    """Execution status of optional read-only (GET/HEAD) network validation."""
    UNVALIDATED = "unvalidated"
    REACHABLE = "reachable"
    UNREACHABLE = "unreachable"
    PROTECTED_AUTH = "protected_auth"        # 401/403 requiring credentials
    METHOD_NOT_ALLOWED = "method_not_allowed"  # 405 Method Not Allowed
    SCOPE_BLOCKED = "scope_blocked"          # Blocked by Anti-SSRF or scope gate
    RATE_LIMITED = "rate_limited"            # 429 Too Many Requests
    ERROR = "error"


class ParameterLocation(str, Enum):
    """Location of an API parameter."""
    QUERY = "query"
    PATH = "path"
    BODY = "body"
    HEADER = "header"
    COOKIE = "cookie"


class ApiParameter(BaseModel):
    """Identified parameter schema and metadata."""
    name: str
    location: ParameterLocation = ParameterLocation.QUERY
    data_type: str = "string"
    required: bool = False
    example_value: Optional[str] = None
    description: Optional[str] = None


class ApiEndpoint(BaseModel):
    """Authoritative API endpoint entity."""
    endpoint_id: str
    session_id: str
    raw_reference: str
    canonical_url: str
    canonical_path: str
    base_url: str
    http_method: str = "GET"
    methods_declared: List[str] = Field(default_factory=list)
    methods_observed: List[str] = Field(default_factory=list)
    methods_inferred: List[str] = Field(default_factory=list)
    category: ApiEndpointCategory = ApiEndpointCategory.REST_API
    style: ApiStyle = ApiStyle.RESTFUL
    api_version: Optional[str] = None
    resolution_status: ResolutionFidelity = ResolutionFidelity.FULLY_RESOLVED
    scope_boundary: ScopeBoundary = ScopeBoundary.IN_SCOPE
    is_external: bool = False
    host: Optional[str] = None
    resource_noun: Optional[str] = None
    parameters: List[ApiParameter] = Field(default_factory=list)
    content_types: List[str] = Field(default_factory=lambda: ["application/json"])
    auth_required: bool = False
    provenance: str = "stage34_api_intelligence"
    confidence: float = 0.90
    confidence_reason: Optional[str] = None
    validation_status: ValidationStatus = ValidationStatus.UNVALIDATED
    http_status_code: Optional[int] = None
    response_time_ms: Optional[float] = None
    headers_detected: Dict[str, str] = Field(default_factory=dict)
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_historical: bool = False


class ApiEndpointGroup(BaseModel):
    """Logical grouping of endpoints by origin, version, and resource noun."""
    group_id: str
    session_id: str
    base_url: str
    version_prefix: Optional[str] = None
    resource_noun: str
    style: ApiStyle = ApiStyle.RESTFUL
    total_endpoints: int = 0
    methods_present: List[str] = Field(default_factory=list)
    parameters_count: int = 0
    auth_percentage: float = 0.0
    endpoint_ids: List[str] = Field(default_factory=list)


class ApiIntelligenceConfig(BaseModel):
    """Execution configuration for API endpoint intelligence."""
    target: str
    profile: str = "comprehensive_api_intelligence"
    max_endpoints: int = 2000
    enable_method_inference: bool = True
    enable_grouping: bool = True
    enable_validation: bool = False       # Strictly OPTIONAL & disabled by default
    validation_timeout: float = 3.0       # Seconds
    validation_concurrency: int = 5
    rate_limit_rps: float = 10.0
    allowed_validation_methods: List[str] = Field(default_factory=lambda: ["GET", "HEAD"])
    allow_private_ips: bool = False       # Strict Anti-SSRF enforcement
    include_js_endpoints: bool = True     # Ingest Stage 33 JS references
    include_crawl_urls: bool = True       # Ingest Stage 25 crawler URLs
    include_historical_urls: bool = True  # Ingest Stage 27 archive URLs
    include_http_intel: bool = True       # Ingest Stage 24 HTTP response data
    custom_headers: Dict[str, str] = Field(default_factory=dict)


class ApiIntelligenceSession(BaseModel):
    """Execution record and intelligence dossier for API endpoint intelligence."""
    session_id: str
    target: str
    profile: str
    status: str = "completed"
    total_endpoints: int = 0
    unique_paths: int = 0
    total_groups: int = 0
    total_parameters: int = 0
    resolved_count: int = 0
    parameterized_count: int = 0
    partially_resolved_count: int = 0
    dynamic_count: int = 0
    validated_count: int = 0
    auth_required_count: int = 0
    endpoints: List[ApiEndpoint] = Field(default_factory=list)
    groups: List[ApiEndpointGroup] = Field(default_factory=list)
    statistics: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    metadata_json: Optional[str] = None


class ApiEndpointDiff(BaseModel):
    """Temporal differential analysis between two intelligence sessions."""
    session_id_1: str
    session_id_2: str
    new_endpoints: List[str] = Field(default_factory=list)
    removed_endpoints: List[str] = Field(default_factory=list)
    modified_methods: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    new_parameters: Dict[str, List[str]] = Field(default_factory=dict)
    version_changes: Dict[str, str] = Field(default_factory=dict)
    computed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
