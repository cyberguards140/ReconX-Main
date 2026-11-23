"""ReconX Stage 34 — Canonical Endpoint Normalizer.

Standardizes URL schemes, hosts, path representations, parameter placeholders,
extracts API versioning and resource nouns, and classifies target scope boundaries.
"""

from __future__ import annotations

import ipaddress
import posixpath
import re
from typing import List, Optional, Set, Tuple
from urllib.parse import parse_qsl, unquote, urljoin, urlparse, urlsplit, urlunparse, urlunsplit

from reconx.core.api_intelligence.models import (
    ApiEndpointCategory,
    ApiParameter,
    ApiStyle,
    ParameterLocation,
    ResolutionFidelity,
    ScopeBoundary,
)

# Sensitive parameter keys to sanitize/redact
SENSITIVE_PARAM_PATTERNS = {
    "token", "apikey", "api_key", "secret", "password", "passwd",
    "auth", "bearer", "jwt", "session", "access_token", "refresh_token",
    "private_key", "client_secret",
}

# Version prefix pattern: /v1, /v2.1, /v1alpha, /2024-01-01, /api/v3
VERSION_PATTERN = re.compile(
    r"(?:^|/)(v\d+(?:\.\d+)?(?:alpha|beta)?|\d{4}-\d{2}-\d{2})(?:/|$)",
    re.IGNORECASE,
)

# Placeholder replacement patterns
COLON_PARAM_PATTERN = re.compile(r":([a-zA-Z0-9_]+)")
ANGLE_PARAM_PATTERN = re.compile(r"<([a-zA-Z0-9_]+)>")


class CanonicalEndpointNormalizer:
    """Canonical normalizer for API endpoint paths and URLs."""

    @staticmethod
    def normalize_url(raw_url: str, base_url: Optional[str] = None) -> Tuple[str, str, str]:
        """Normalize URL into (canonical_url, canonical_path, base_url).

        Handles protocol lowercase, default ports, path resolution, multiple slashes,
        and parameter template formatting.
        """
        if not raw_url:
            return ("", "/", base_url or "")

        raw_url = raw_url.strip()

        # If relative path, join with base_url
        if base_url and not (raw_url.startswith("http://") or raw_url.startswith("https://") or raw_url.startswith("wss://") or raw_url.startswith("ws://")):
            # Ensure base_url has trailing slash if path is relative
            joined = urljoin(base_url.rstrip("/") + "/", raw_url.lstrip("/"))
            raw_url = joined

        parsed = urlsplit(raw_url)
        scheme = parsed.scheme.lower() if parsed.scheme else "https"
        netloc = parsed.netloc.lower()

        # Strip standard default ports
        if ":" in netloc:
            host_parts = netloc.split(":")
            host_part = host_parts[0]
            port_part = host_parts[1]
            if (scheme in ("http", "ws") and port_part == "80") or (scheme in ("https", "wss") and port_part == "443"):
                netloc = host_part

        # Punycode/IDN handling
        try:
            netloc = netloc.encode("idna").decode("ascii")
        except Exception:
            pass

        # Normalize path
        path = parsed.path or "/"
        canonical_path = CanonicalEndpointNormalizer.normalize_path(path)

        # Base URL construction
        if netloc:
            resolved_base_url = f"{scheme}://{netloc}"
        else:
            resolved_base_url = base_url or ""

        # Reconstruct canonical URL (preserving query if present)
        query = CanonicalEndpointNormalizer.normalize_query_string(parsed.query)
        canonical_url = urlunsplit((
            scheme if netloc else "",
            netloc,
            canonical_path,
            query,
            "",  # Remove fragment
        ))

        return canonical_url, canonical_path, resolved_base_url

    @staticmethod
    def normalize_path(path: str) -> str:
        """Normalize path segments, parameter placeholders, and trailing slashes."""
        if not path:
            return "/"

        # Unquote safe characters
        try:
            path = unquote(path)
        except Exception:
            pass

        # Standardize parameter placeholders: :id -> {id}, <id> -> {id}
        path = COLON_PARAM_PATTERN.sub(r"{\1}", path)
        path = ANGLE_PARAM_PATTERN.sub(r"{\1}", path)

        # Collapse repeated slashes: ///api//v1///users -> /api/v1/users
        path = re.sub(r"/+", "/", path)

        # Normalize relative traversal dots (/a/b/../c -> /a/c)
        if "/." in path:
            path = posixpath.normpath(path)

        # Ensure leading slash
        if not path.startswith("/"):
            path = "/" + path

        # Strip trailing slash if path length > 1
        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/")

        return path

    @staticmethod
    def normalize_query_string(query_string: str) -> str:
        """Sort and sanitize query parameters."""
        if not query_string:
            return ""

        pairs = parse_qsl(query_string, keep_blank_values=True)
        if not pairs:
            return ""

        # Sort by key
        sorted_pairs = sorted(pairs, key=lambda x: x[0])
        sanitized = []
        for k, v in sorted_pairs:
            lower_k = k.lower()
            if any(p in lower_k for p in SENSITIVE_PARAM_PATTERNS):
                sanitized.append(f"{k}=[REDACTED]")
            else:
                sanitized.append(f"{k}={v}")

        return "&".join(sanitized)

    @staticmethod
    def extract_parameters_from_path_and_query(path: str, query_string: str) -> List[ApiParameter]:
        """Extract both path placeholders and query parameters into strongly-typed ApiParameter."""
        parameters: List[ApiParameter] = []
        seen_names: Set[Tuple[str, str]] = set()

        # Path placeholders e.g. {user_id}
        for match in re.finditer(r"\{([a-zA-Z0-9_]+)\}", path):
            param_name = match.group(1)
            key = (param_name, "path")
            if key not in seen_names:
                seen_names.add(key)
                parameters.append(
                    ApiParameter(
                        name=param_name,
                        location=ParameterLocation.PATH,
                        data_type="string",
                        required=True,
                        description=f"Path parameter {param_name}",
                    )
                )

        # Query parameters
        if query_string:
            for k, v in parse_qsl(query_string, keep_blank_values=True):
                key = (k, "query")
                if key not in seen_names:
                    seen_names.add(key)
                    is_redacted = "[REDACTED]" in v
                    parameters.append(
                        ApiParameter(
                            name=k,
                            location=ParameterLocation.QUERY,
                            data_type="string",
                            required=False,
                            example_value=None if is_redacted else v,
                            description=f"Query parameter {k}",
                        )
                    )

        return parameters

    @staticmethod
    def extract_version_prefix(path: str) -> Optional[str]:
        """Detect and return API version prefix if present (e.g. 'v1', 'v2', '2024-01-01')."""
        match = VERSION_PATTERN.search(path)
        if match:
            return match.group(1).lower()
        return None

    @staticmethod
    def extract_resource_noun(path: str) -> str:
        """Extract primary resource entity/controller noun from path.

        e.g.:
        /api/v1/users/{id}/orders -> users
        /v2/products/search -> products
        /auth/login -> auth
        /graphql -> graphql
        """
        clean_path = path.strip("/")
        if not clean_path:
            return "root"

        segments = [s for s in clean_path.split("/") if s]
        # Filter out common prefix markers
        filtered = []
        for s in segments:
            low = s.lower()
            if low in ("api", "rest", "services", "v1", "v2", "v3", "v4", "v5") or VERSION_PATTERN.match(s):
                continue
            if s.startswith("{") and s.endswith("}"):
                continue
            filtered.append(s.lower())

        if filtered:
            return filtered[0]
        return segments[0].lower() if segments else "root"

    @staticmethod
    def detect_style_and_category(path: str, url: str) -> Tuple[ApiStyle, ApiEndpointCategory]:
        """Infer API architectural style and functional category."""
        low_path = path.lower()
        low_url = url.lower()

        if "graphql" in low_path:
            return ApiStyle.GRAPHQL, ApiEndpointCategory.GRAPHQL

        if low_url.startswith("wss://") or low_url.startswith("ws://") or "/ws" in low_path or "/socket" in low_path:
            return ApiStyle.WEBSOCKET, ApiEndpointCategory.WEBSOCKET

        if "/events" in low_path or "/sse" in low_path:
            return ApiStyle.SERVER_SENT_EVENTS, ApiEndpointCategory.REST_API

        if "swagger" in low_path or "openapi" in low_path or low_path.endswith(".json") and "api" in low_path:
            return ApiStyle.OPENAPI_SPEC, ApiEndpointCategory.DOCS_SPEC

        if "/rpc" in low_path or "/jsonrpc" in low_path:
            return ApiStyle.RPC_JSON, ApiEndpointCategory.RPC_API

        if "/xmlrpc" in low_path:
            return ApiStyle.RPC_XML, ApiEndpointCategory.RPC_API

        if any(auth_kw in low_path for auth_kw in ("/auth", "/login", "/oauth", "/token", "/signup", "/session", "/logout")):
            return ApiStyle.RESTFUL, ApiEndpointCategory.AUTH_ROUTE

        if any(h_kw in low_path for h_kw in ("/health", "/healthz", "/live", "/ready", "/metrics", "/status", "/ping")):
            return ApiStyle.RESTFUL, ApiEndpointCategory.HEALTH_METRICS

        if any(f_kw in low_path for f_kw in ("/upload", "/download", "/files", "/export", "/import")):
            return ApiStyle.RESTFUL, ApiEndpointCategory.FILE_TRANSFER

        if any(w_kw in low_path for w_kw in ("/webhook", "/hooks", "/callback")):
            return ApiStyle.RESTFUL, ApiEndpointCategory.WEBHOOK

        return ApiStyle.RESTFUL, ApiEndpointCategory.REST_API

    @staticmethod
    def determine_resolution_fidelity(path: str) -> ResolutionFidelity:
        """Classify resolution fidelity of endpoint path."""
        if "{" in path and "}" in path:
            return ResolutionFidelity.PARAMETERIZED
        if any(dyn_marker in path for dyn_marker in ("${", "%s", "%d", "+", "undefined", "[object")):
            return ResolutionFidelity.PARTIALLY_RESOLVED
        return ResolutionFidelity.FULLY_RESOLVED

    @staticmethod
    def classify_scope_boundary(
        host: Optional[str],
        target_domain: str,
        allow_private_ips: bool = False,
    ) -> Tuple[ScopeBoundary, bool]:
        """Determine scope boundary and Anti-SSRF classification.

        Returns (ScopeBoundary, is_external).
        """
        if not host:
            return ScopeBoundary.IN_SCOPE, False

        clean_host = host.split(":")[0].strip().lower()
        clean_target = target_domain.split(":")[0].strip().lower()

        # Check for IP address / loopback / RFC1918 private / metadata
        try:
            ip_obj = ipaddress.ip_address(clean_host)
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_multicast or str(ip_obj) == "169.254.169.254":
                if not allow_private_ips:
                    return ScopeBoundary.INTERNAL, True
                return ScopeBoundary.IN_SCOPE, False
        except ValueError:
            pass

        # Check localhost / internal hostname
        if clean_host in ("localhost", "127.0.0.1", "::1", "metadata.google.internal") or clean_host.endswith(".internal") or clean_host.endswith(".local"):
            if not allow_private_ips:
                return ScopeBoundary.INTERNAL, True
            return ScopeBoundary.IN_SCOPE, False

        # In-scope subdomain matching
        if clean_host == clean_target or clean_host.endswith("." + clean_target):
            return ScopeBoundary.IN_SCOPE, False

        return ScopeBoundary.THIRD_PARTY, True
