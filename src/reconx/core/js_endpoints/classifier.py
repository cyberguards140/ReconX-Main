"""ReconX Stage 33 — Explainable Endpoint & Confidence Classifier.

Classifies extracted JavaScript endpoint references into semantic categories
(REST API, GraphQL, Auth route, Health check, WebSocket, RPC, etc.) with explainable confidence scoring.
"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple
from urllib.parse import urlsplit

from reconx.core.js_endpoints.models import (
    EndpointCategory,
    ExtractionConfidence,
    HttpClientType,
    ResolutionStatus,
)


class EndpointClassifier:
    """Classifies endpoint paths and assigns explainable confidence metrics."""

    STATIC_EXTENSIONS = {
        ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".avif",
        ".css", ".woff", ".woff2", ".ttf", ".eot", ".otf",
        ".pdf", ".zip", ".tar", ".gz", ".mp4", ".mp3", ".webm",
    }

    AUTH_KEYWORDS = {"login", "logout", "signin", "signout", "auth", "oauth", "token", "session", "sso", "saml", "register", "signup"}
    HEALTH_KEYWORDS = {"health", "healthz", "status", "ping", "live", "ready", "readyz"}
    DOC_KEYWORDS = {"swagger", "openapi", "api-docs", "graphql-schema", "doc", "docs"}

    API_VERSION_RE = re.compile(r'/(v[0-9]+(?:\.[0-9]+)?)\b|api_version=([^&]+)|v=([0-9]+)', re.IGNORECASE)

    @classmethod
    def classify_endpoint(
        cls,
        endpoint_str: str,
        http_client: HttpClientType = HttpClientType.NONE,
        resolution_status: ResolutionStatus = ResolutionStatus.RESOLVED,
        method: Optional[str] = None,
    ) -> Tuple[EndpointCategory, float, ExtractionConfidence, str, Optional[str], Optional[str]]:
        """Determine endpoint category, confidence score, confidence level, reason, api_version, and base_path."""
        low = endpoint_str.lower()
        category = EndpointCategory.UNKNOWN
        confidence = 0.50
        reason_parts: List[str] = []
        api_version: Optional[str] = None
        base_path: Optional[str] = None

        # 1. API Version detection
        v_match = cls.API_VERSION_RE.search(low)
        if v_match:
            api_version = v_match.group(1) or v_match.group(2) or v_match.group(3)
            reason_parts.append(f"Contains API version indicator '{api_version}'")

        # 2. Extract Base Path (e.g. /api/v1, /api, /v1)
        if low.startswith("/api/v"):
            m = re.match(r"^(/api/v[0-9]+(?:\.[0-9]+)?)", low)
            if m:
                base_path = m.group(1)
        elif low.startswith("/api"):
            base_path = "/api"

        # 3. Categorization
        if low.startswith("ws://") or low.startswith("wss://") or http_client == HttpClientType.WEBSOCKET_CTOR:
            category = EndpointCategory.WEBSOCKET
            confidence = 0.95
            reason_parts.append("WebSocket URI scheme or constructor target")
        elif http_client == HttpClientType.EVENT_SOURCE_CTOR:
            category = EndpointCategory.EVENT_SOURCE
            confidence = 0.95
            reason_parts.append("EventSource constructor invocation")
        elif "graphql" in low or "/gql" in low:
            category = EndpointCategory.GRAPHQL
            confidence = 0.92
            reason_parts.append("Path matches GraphQL service identifier (/graphql, /gql)")
        elif any(kw in low for kw in cls.DOC_KEYWORDS):
            category = EndpointCategory.DOCUMENTATION_SCHEMA
            confidence = 0.90
            reason_parts.append("Path references API documentation or schema resources")
        elif any(f"/{kw}" in low or f"{kw}/" in low or low.endswith(f"/{kw}") for kw in cls.AUTH_KEYWORDS):
            category = EndpointCategory.AUTH_ROUTE
            confidence = 0.90
            reason_parts.append("Path structure matches authentication/session endpoints")
        elif any(f"/{kw}" in low or low.endswith(f"/{kw}") for kw in cls.HEALTH_KEYWORDS):
            category = EndpointCategory.HEALTH_CHECK
            confidence = 0.90
            reason_parts.append("Path structure matches service health/readiness probe")
        elif any(low.endswith(ext) or f"{ext}?" in low for ext in cls.STATIC_EXTENSIONS):
            category = EndpointCategory.STATIC_ASSET
            confidence = 0.95
            reason_parts.append("Path points to a static media, stylesheet, or font file")
        elif low.startswith("/api/") or "/api/" in low or low.startswith("/v1/") or low.startswith("/v2/"):
            category = EndpointCategory.REST_API
            confidence = 0.88
            reason_parts.append("Path contains REST API prefix (/api/, /v1/, /v2/)")
        elif low.startswith("http://") or low.startswith("https://"):
            category = EndpointCategory.EXTERNAL_SERVICE
            confidence = 0.85
            reason_parts.append("Absolute HTTP/HTTPS reference")
        elif low.startswith("/"):
            category = EndpointCategory.INTERNAL_ROUTE
            confidence = 0.70
            reason_parts.append("Root-relative internal application route")
        else:
            category = EndpointCategory.UNKNOWN
            confidence = 0.40
            reason_parts.append("Relative string token without explicit network caller")

        # 4. HTTP Client boost
        if http_client != HttpClientType.NONE:
            confidence = min(0.99, confidence + 0.10)
            reason_parts.append(f"Invoked directly via '{http_client.value}' client API")

        # 5. Method boost
        if method and method not in ("GET", "BASE_URL"):
            confidence = min(0.99, confidence + 0.05)
            reason_parts.append(f"Explicitly specifies HTTP method '{method}'")

        # 6. Resolution status adjustments
        if resolution_status == ResolutionStatus.PARTIALLY_RESOLVED:
            confidence = min(confidence, 0.75)
            reason_parts.append("Partially resolved dynamic expression (static parts preserved)")
        elif resolution_status == ResolutionStatus.UNRESOLVED:
            confidence = min(confidence, 0.45)
            reason_parts.append("Unresolved dynamic expression variable")

        # 7. Map numerical confidence to explainable level enum
        if confidence >= 0.95:
            conf_level = ExtractionConfidence.CONFIRMED_STATIC
        elif confidence >= 0.85:
            conf_level = ExtractionConfidence.HIGH_REQUEST
        elif confidence >= 0.70:
            conf_level = ExtractionConfidence.MEDIUM_API_LIKE
        elif resolution_status == ResolutionStatus.PARTIALLY_RESOLVED:
            conf_level = ExtractionConfidence.PARTIAL_DYNAMIC
        elif resolution_status == ResolutionStatus.UNRESOLVED:
            conf_level = ExtractionConfidence.UNRESOLVED_DYNAMIC
        else:
            conf_level = ExtractionConfidence.LOW_STRING

        explainable_reason = "; ".join(reason_parts)
        return category, confidence, conf_level, explainable_reason, api_version, base_path
