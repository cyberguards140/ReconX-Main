"""ReconX Stage 33 — JavaScript Endpoint & Reference Extraction Data Models.

Defines strongly-typed Pydantic V2 schemas for AST-extracted endpoints,
HTTP-client references, parameters, GraphQL queries, WebSockets, and hosting boundaries.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class EndpointCategory(str, Enum):
    """Semantic classification of an extracted endpoint or resource reference."""
    REST_API = "rest_api"
    GRAPHQL = "graphql"
    WEBSOCKET = "websocket"
    EVENT_SOURCE = "event_source"
    INTERNAL_ROUTE = "internal_route"
    STATIC_ASSET = "static_asset"
    EXTERNAL_SERVICE = "external_service"
    AUTH_ROUTE = "auth_route"
    HEALTH_CHECK = "health_check"
    RPC_API = "rpc_api"
    DOCUMENTATION_SCHEMA = "documentation_schema"
    ENVIRONMENT_CONFIG = "environment_config"
    UNKNOWN = "unknown"


class ResolutionStatus(str, Enum):
    """Resolution fidelity of an extracted string or dynamic expression."""
    RESOLVED = "resolved"  # Direct literal or successfully constant-propagated
    PARTIALLY_RESOLVED = "partially_resolved"  # Template literal or partial concatenation with unresolved parts
    UNRESOLVED = "unresolved"  # Pure dynamic expression (e.g. config.endpoint)


class AstNodeType(str, Enum):
    """ECMAScript AST node type where the reference was identified."""
    LITERAL = "Literal"
    TEMPLATE_LITERAL = "TemplateLiteral"
    BINARY_EXPRESSION = "BinaryExpression"
    CALL_EXPRESSION = "CallExpression"
    MEMBER_EXPRESSION = "MemberExpression"
    OBJECT_EXPRESSION = "ObjectExpression"
    VARIABLE_DECLARATION = "VariableDeclaration"
    IMPORT_DECLARATION = "ImportDeclaration"
    EXPORT_DECLARATION = "ExportDeclaration"
    NEW_EXPRESSION = "NewExpression"
    SUPPLEMENTAL = "Supplemental"
    UNKNOWN = "Unknown"


class ExtractionMethod(str, Enum):
    """Specific parser method or pattern applied."""
    AST_CALL_ARGUMENT = "ast_call_argument"
    AST_TEMPLATE_LITERAL = "ast_template_literal"
    AST_STRING_LITERAL = "ast_string_literal"
    AST_CONCATENATION = "ast_concatenation"
    AST_OBJECT_PROPERTY = "ast_object_property"
    AST_IMPORT_SPECIFIER = "ast_import_specifier"
    SUPPLEMENTAL_REGEX = "supplemental_regex"


class ExtractionConfidence(str, Enum):
    """Explainable confidence level of the extracted reference."""
    CONFIRMED_STATIC = "confirmed_static"  # 0.95 - 1.00
    HIGH_REQUEST = "high_request"          # 0.85 - 0.94
    MEDIUM_API_LIKE = "medium_api_like"    # 0.70 - 0.84
    LOW_STRING = "low_string"              # 0.40 - 0.69
    PARTIAL_DYNAMIC = "partial_dynamic"    # 0.50 - 0.75
    UNRESOLVED_DYNAMIC = "unresolved_dynamic"  # 0.20 - 0.49


class HttpClientType(str, Enum):
    """Identified client-side network requester or protocol API."""
    FETCH = "fetch"
    XMLHTTPREQUEST = "xmlhttprequest"
    AXIOS = "axios"
    JQUERY_AJAX = "jquery_ajax"
    ANGULAR_HTTP = "angular_http"
    SUPERAGENT = "superagent"
    KY = "ky"
    GOT = "got"
    WEBSOCKET_CTOR = "websocket_ctor"
    EVENT_SOURCE_CTOR = "eventsource_ctor"
    DYNAMIC_IMPORT = "dynamic_import"
    WORKER_CTOR = "worker_ctor"
    NONE = "none"


class ParameterType(str, Enum):
    """Type of extracted parameter identifier."""
    QUERY = "query"
    PATH_PLACEHOLDER = "path_placeholder"
    BODY_FIELD = "body_field"
    HEADER = "header"


class GraphQLOperationType(str, Enum):
    """GraphQL operation type."""
    QUERY = "query"
    MUTATION = "mutation"
    SUBSCRIPTION = "subscription"
    UNKNOWN = "unknown"


class WebSocketProtocol(str, Enum):
    """Real-time transport protocol."""
    WS = "ws"
    WSS = "wss"
    EVENT_SOURCE = "event_source"


class JsHostingBoundary(str, Enum):
    """Hosting relationship of the extracted endpoint to the target application."""
    SAME_ORIGIN = "same_origin"
    SAME_SITE = "same_site"
    FIRST_PARTY = "first_party"
    CDN_HOSTED = "cdn_hosted"
    THIRD_PARTY_HOSTED = "third_party_hosted"
    EXTERNAL_SAAS = "external_saas"
    UNKNOWN = "unknown"


class EndpointProvenance(str, Enum):
    """Provenance origin of the extracted reference."""
    AST_REQUEST_CALL = "ast_request_call"
    AST_CLIENT_CONFIG = "ast_client_config"
    AST_ROUTE_DEFINITION = "ast_route_definition"
    AST_TEMPLATE_LITERAL = "ast_template_literal"
    AST_CONSTANT_PROPAGATION = "ast_constant_propagation"
    DYNAMIC_IMPORT_EXPR = "dynamic_import_expr"
    IMPORT_STATEMENT = "import_statement"
    SUPPLEMENTAL_SCAN = "supplemental_scan"


class JsParameterReference(BaseModel):
    """Extracted parameter identifier associated with an endpoint."""
    param_id: str
    endpoint_id: str
    param_name: str
    param_type: ParameterType = ParameterType.QUERY
    example_literal: Optional[str] = None  # Strictly redacted if token/key
    source_script_url: str
    source_line: Optional[int] = None


class JsGraphQLReference(BaseModel):
    """Statically visible GraphQL endpoint, operation, or query structure."""
    graphql_id: str
    endpoint_url: Optional[str] = None
    operation_type: GraphQLOperationType = GraphQLOperationType.UNKNOWN
    operation_name: Optional[str] = None
    raw_document_snippet: Optional[str] = None
    source_script_url: str
    source_line: Optional[int] = None
    confidence: float = 0.90


class JsWebSocketReference(BaseModel):
    """Real-time WebSocket or EventSource connection reference."""
    ws_id: str
    url: str
    protocol: WebSocketProtocol = WebSocketProtocol.WSS
    constructor_type: HttpClientType = HttpClientType.WEBSOCKET_CTOR
    source_script_url: str
    source_line: Optional[int] = None
    is_secure: bool = True
    confidence: float = 0.95


class JsHostReference(BaseModel):
    """External hostname or domain referenced in client-side code."""
    host_id: str
    hostname: str
    port: Optional[int] = None
    scheme: Optional[str] = None
    hosting_classification: JsHostingBoundary = JsHostingBoundary.UNKNOWN
    service_name: Optional[str] = None
    source_script_url: str
    reference_count: int = 1


class JsEndpointReference(BaseModel):
    """Canonical representation of an extracted JavaScript endpoint reference."""
    endpoint_id: str
    raw_reference: str
    normalized_endpoint: str
    base_path: Optional[str] = None
    category: EndpointCategory = EndpointCategory.REST_API
    resolution_status: ResolutionStatus = ResolutionStatus.RESOLVED
    ast_node_type: AstNodeType = AstNodeType.LITERAL
    extraction_method: ExtractionMethod = ExtractionMethod.AST_STRING_LITERAL
    confidence: float = 0.85
    confidence_level: ExtractionConfidence = ExtractionConfidence.HIGH_REQUEST
    confidence_reason: str = ""
    http_method: Optional[str] = None
    http_client: HttpClientType = HttpClientType.NONE
    source_script_url: str
    source_line: Optional[int] = None
    source_column: Optional[int] = None
    referring_page: Optional[str] = None
    query_parameters: List[str] = Field(default_factory=list)
    path_parameters: List[str] = Field(default_factory=list)
    api_version: Optional[str] = None
    host: Optional[str] = None
    hosting_boundary: JsHostingBoundary = JsHostingBoundary.SAME_ORIGIN
    is_external: bool = False
    headers_referenced: List[str] = Field(default_factory=list)
    content_type_referenced: Optional[str] = None
    timeout_ms: Optional[int] = None
    provenance: EndpointProvenance = EndpointProvenance.AST_REQUEST_CALL
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_historical: bool = False


class JsExtractionConfig(BaseModel):
    """Execution configuration for JavaScript endpoint extraction."""
    target: str
    profile: str = "comprehensive_endpoint_extraction"
    max_scripts: int = 500
    max_script_size_bytes: int = 5_000_000
    ast_max_depth: int = 50
    ast_max_nodes: int = 50_000
    enable_constant_propagation: bool = True
    include_fetch_xhr: bool = True
    include_axios_clients: bool = True
    include_graphql: bool = True
    include_websockets: bool = True
    include_parameters: bool = True
    include_hosts: bool = True
    include_documentation_refs: bool = True
    include_dynamic_unresolved: bool = True
    include_historical: bool = True
    verify_ssl: bool = False
    allow_private_ips: bool = False
    timeout: float = 10.0
    rate_limit: int = 15


class JsExtractionSession(BaseModel):
    """Persisted session containing extracted endpoint intelligence."""
    session_id: str
    target: str
    config: JsExtractionConfig
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    status: str = "in_progress"
    total_endpoints: int = 0
    resolved_endpoints: int = 0
    partially_resolved_endpoints: int = 0
    unresolved_endpoints: int = 0
    total_parameters: int = 0
    total_graphql_refs: int = 0
    total_websocket_refs: int = 0
    total_host_refs: int = 0
    endpoints: List[JsEndpointReference] = Field(default_factory=list)
    parameters: List[JsParameterReference] = Field(default_factory=list)
    graphql_refs: List[JsGraphQLReference] = Field(default_factory=list)
    websocket_refs: List[JsWebSocketReference] = Field(default_factory=list)
    host_refs: List[JsHostReference] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
