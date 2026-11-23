"""ReconX Stage 33 — JavaScript Endpoint & Reference Extraction Subsystem.

Exports data models, AST parser, HTTP client recognizer, parameter extractor,
GraphQL and WebSocket extractors, and the central singleton service.
"""

from reconx.core.js_endpoints.ast_parser import (
    AstNode,
    BinaryExpressionNode,
    CallExpressionNode,
    IdentifierNode,
    JsAstParser,
    LiteralNode,
    MemberExpressionNode,
    ObjectExpressionNode,
    TemplateLiteralNode,
)
from reconx.core.js_endpoints.catalogue import (
    STAGE33_PROFILES,
    get_stage33_js_endpoints_catalogue,
)
from reconx.core.js_endpoints.classifier import EndpointClassifier
from reconx.core.js_endpoints.clients import HttpClientPatternRecognizer, RecognizedRequestCall
from reconx.core.js_endpoints.graphql import GraphQLReferenceExtractor
from reconx.core.js_endpoints.history import JsEndpointHistoricalTracker
from reconx.core.js_endpoints.hosts import HostReferenceExtractor
from reconx.core.js_endpoints.models import (
    AstNodeType,
    EndpointCategory,
    EndpointProvenance,
    ExtractionConfidence,
    ExtractionMethod,
    GraphQLOperationType,
    HttpClientType,
    JsEndpointReference,
    JsExtractionConfig,
    JsExtractionSession,
    JsGraphQLReference,
    JsHostReference,
    JsHostingBoundary,
    JsParameterReference,
    JsWebSocketReference,
    ParameterType,
    ResolutionStatus,
    WebSocketProtocol,
)
from reconx.core.js_endpoints.parameters import ParameterExtractor
from reconx.core.js_endpoints.service import (
    JsEndpointExtractionService,
    js_endpoint_service,
)
from reconx.core.js_endpoints.websockets import WebSocketReferenceExtractor

__all__ = [
    "AstNode",
    "AstNodeType",
    "BinaryExpressionNode",
    "CallExpressionNode",
    "EndpointCategory",
    "EndpointClassifier",
    "EndpointProvenance",
    "ExtractionConfidence",
    "ExtractionMethod",
    "GraphQLOperationType",
    "GraphQLReferenceExtractor",
    "HostReferenceExtractor",
    "HttpClientPatternRecognizer",
    "HttpClientType",
    "IdentifierNode",
    "JsAstParser",
    "JsEndpointHistoricalTracker",
    "JsEndpointReference",
    "JsExtractionConfig",
    "JsExtractionSession",
    "JsGraphQLReference",
    "JsHostReference",
    "JsHostingBoundary",
    "JsParameterReference",
    "JsWebSocketReference",
    "LiteralNode",
    "MemberExpressionNode",
    "ObjectExpressionNode",
    "ParameterExtractor",
    "ParameterType",
    "RecognizedRequestCall",
    "ResolutionStatus",
    "STAGE33_PROFILES",
    "TemplateLiteralNode",
    "WebSocketProtocol",
    "WebSocketReferenceExtractor",
    "get_stage33_js_endpoints_catalogue",
    "js_endpoint_service",
    "JsEndpointExtractionService",
]
