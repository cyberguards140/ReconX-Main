"""ReconX Stage 26 — Static JavaScript Parser & Reference Extraction Engine.

Performs deterministic static analysis of ECMAScript source code without executing code,
extracting API endpoints, network calls, dynamic imports, workers, and source maps.
"""

from __future__ import annotations

import logging
import re
import uuid
from typing import List, Optional, Set, Tuple
from urllib.parse import urlsplit

from reconx.core.crawler.normalizer import UrlNormalizer
from reconx.core.crawler.scope import ScopeValidator
from reconx.core.js.models import (
    DiscoveryMethod,
    DynamicImportReference,
    EndpointCategory,
    ExtractedEndpoint,
    ReferenceConfidence,
    ScopeDecision,
    WorkerObservation,
)

logger = logging.getLogger("reconx.core.js.parser")

# RegEx patterns for API endpoints, URLs, and network callers
API_PATH_PATTERNS = [
    # Explicit API, versioned, or GraphQL routes
    r"""(?P<quote>["'`])(?P<path>/(?:api|v[0-9]+|rest|graphql|oauth|auth|user|admin|account|service|webhook|data)(?:/[a-zA-Z0-9_\-./?&=%#:]*)?)(?P=quote)""",
    # Absolute HTTP / HTTPS / WS / WSS URLs
    r"""(?P<quote>["'`])(?P<url>(?:https?|wss?|ftp)://[a-zA-Z0-9_\-.:@]+(?:/[a-zA-Z0-9_\-./?&=%#:]*)?)(?P=quote)""",
]

FETCH_CALL_PATTERN = re.compile(
    r"""(?:fetch|axios(?:\.[a-z]+)?|\$\.(?:ajax|get|post)|http(?:\.[a-z]+)?)\s*\(\s*(?P<quote>["'`])(?P<target>[^"'`\s]+)(?P=quote)""",
    re.IGNORECASE,
)

XHR_OPEN_PATTERN = re.compile(
    r"""\.open\s*\(\s*["'](?:GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)["']\s*,\s*(?P<quote>["'`])(?P<target>[^"'`\s]+)(?P=quote)""",
    re.IGNORECASE,
)

WEBSOCKET_PATTERN = re.compile(
    r"""new\s+(?:WebSocket|EventSource)\s*\(\s*(?P<quote>["'`])(?P<target>[^"'`\s]+)(?P=quote)""",
    re.IGNORECASE,
)

DYNAMIC_IMPORT_PATTERN = re.compile(
    r"""import\s*\(\s*(?P<quote>["'`])(?P<specifier>[^"'`\s]+)(?P=quote)\s*\)""",
    re.IGNORECASE,
)

WORKER_PATTERN = re.compile(
    r"""new\s+(?P<type>Worker|SharedWorker)\s*\(\s*(?P<quote>["'`])(?P<path>[^"'`\s]+)(?P=quote)""",
    re.IGNORECASE,
)

SERVICE_WORKER_PATTERN = re.compile(
    r"""(?:navigator\.)?serviceWorker\.register\s*\(\s*(?P<quote>["'`])(?P<path>[^"'`\s]+)(?P=quote)""",
    re.IGNORECASE,
)

SOURCEMAP_PATTERN = re.compile(
    r"""(?://|/\*)[#@]\s*sourceMappingURL=(?P<url>[^\s*]+)""",
    re.IGNORECASE,
)


class StaticJavaScriptParser:
    """Safe, high-throughput static parser for ECMAScript bundles."""

    def __init__(self, scope_validator: Optional[ScopeValidator] = None):
        self.scope_validator = scope_validator

    def _determine_category(self, raw_ref: str) -> EndpointCategory:
        """Classify reference into semantic endpoint category."""
        low = raw_ref.lower()
        if low.startswith("ws://") or low.startswith("wss://"):
            return EndpointCategory.WEBSOCKET
        elif "graphql" in low:
            return EndpointCategory.GRAPHQL
        elif any(low.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".svg", ".gif", ".css", ".woff", ".woff2", ".ttf")):
            return EndpointCategory.STATIC_ASSET
        elif low.startswith("http://") or low.startswith("https://"):
            return EndpointCategory.REST_API
        elif low.startswith("/"):
            return EndpointCategory.REST_API
        return EndpointCategory.UNKNOWN

    def _determine_scope(self, normalized_url: str) -> ScopeDecision:
        """Evaluate reference against scope boundaries."""
        if not self.scope_validator or not normalized_url:
            return ScopeDecision.IN_SCOPE
        in_scope, dec = self.scope_validator.evaluate(normalized_url)
        val = dec.value if hasattr(dec, "value") else str(dec)
        if val in ("same_hostname", "same_origin", "in_scope"):
            return ScopeDecision.IN_SCOPE
        elif val == "approved_subdomain":
            return ScopeDecision.APPROVED_SUBDOMAIN
        elif val in ("external_domain", "denied_pattern"):
            return ScopeDecision.EXTERNAL_DOMAIN
        elif val in ("private_address", "ssrf_blocked"):
            return ScopeDecision.PRIVATE_ADDRESS
        return ScopeDecision.IN_SCOPE if in_scope else ScopeDecision.OUT_OF_SCOPE

    def parse_script(
        self,
        code: str,
        script_url: str,
        parent_page_url: Optional[str] = None,
    ) -> dict:
        """Convenience method returning extracted artifacts as a dictionary."""
        endpoints, dynamic_imports, workers, source_map_url = self.extract_endpoints_and_resources(
            js_code=code,
            source_script_url=script_url,
            parent_page_url=parent_page_url,
        )
        from reconx.core.js.models import SourceMapObservation
        sourcemaps = []
        if source_map_url:
            sourcemaps.append(SourceMapObservation(
                source_map_id=f"smap_{uuid.uuid4().hex[:12]}",
                source_script_url=script_url,
                source_map_url=source_map_url,
            ))
        return {
            "endpoints": endpoints,
            "dynamic_imports": dynamic_imports,
            "workers": workers,
            "sourcemaps": sourcemaps,
            "source_map_url": source_map_url,
        }

    def extract_endpoints_and_resources(
        self,
        js_code: str,
        source_script_url: str,
        parent_page_url: Optional[str] = None,
    ) -> Tuple[List[ExtractedEndpoint], List[DynamicImportReference], List[WorkerObservation], Optional[str]]:
        """Statically parse JavaScript code and extract endpoints, dynamic imports, workers, and source maps.
        
        Args:
            js_code: Raw JavaScript source code text.
            source_script_url: URL location of the script bundle.
            parent_page_url: Web page embedding or loading this script.
            
        Returns:
            Tuple of (endpoints, dynamic_imports, workers, source_map_url).
        """
        if not js_code or not js_code.strip() or len(js_code) > 5 * 1024 * 1024:
            return [], [], [], None

        base_url = parent_page_url or source_script_url

        endpoints: List[ExtractedEndpoint] = []
        dynamic_imports: List[DynamicImportReference] = []
        workers: List[WorkerObservation] = []
        source_map_url: Optional[str] = None

        seen_endpoints: Set[str] = set()

        # 1. Source Map Detection
        m_map = SOURCEMAP_PATTERN.search(js_code)
        if m_map:
            raw_map = m_map.group("url").strip()
            source_map_url = UrlNormalizer.normalize(raw_map, base_url=source_script_url)

        # 2. Dynamic Import Expressions (`import('...')`)
        for m in DYNAMIC_IMPORT_PATTERN.finditer(js_code):
            specifier = m.group("specifier").strip()
            resolved = UrlNormalizer.normalize(specifier, base_url=source_script_url)
            line_no = js_code[:m.start()].count("\n") + 1
            dynamic_imports.append(DynamicImportReference(
                import_id=f"imp_{uuid.uuid4().hex[:12]}",
                source_script_url=source_script_url,
                imported_specifier=specifier,
                resolved_chunk_url=resolved or None,
                is_lazy_loaded=True,
                line_number=line_no,
            ))

        # 3. Web Worker & SharedWorker Constructors
        for m in WORKER_PATTERN.finditer(js_code):
            w_type = "web_worker" if m.group("type").lower() == "worker" else "shared_worker"
            w_path = m.group("path").strip()
            w_norm = UrlNormalizer.normalize(w_path, base_url=base_url)
            line_no = js_code[:m.start()].count("\n") + 1
            workers.append(WorkerObservation(
                worker_id=f"wrk_{uuid.uuid4().hex[:12]}",
                worker_type=w_type,
                script_url=w_norm or w_path,
                source_page_url=base_url,
                source_location=f"Line {line_no}",
            ))

        # 4. Service Worker Registration
        for m in SERVICE_WORKER_PATTERN.finditer(js_code):
            sw_path = m.group("path").strip()
            sw_norm = UrlNormalizer.normalize(sw_path, base_url=base_url)
            line_no = js_code[:m.start()].count("\n") + 1
            workers.append(WorkerObservation(
                worker_id=f"sw_{uuid.uuid4().hex[:12]}",
                worker_type="service_worker",
                script_url=sw_norm or sw_path,
                source_page_url=base_url,
                registration_scope=base_url,
                source_location=f"Line {line_no}",
            ))

        # Helper to register an endpoint candidate
        def add_candidate(raw: str, method_type: DiscoveryMethod, conf: ReferenceConfidence, line: int):
            raw_clean = raw.strip()
            if not raw_clean or len(raw_clean) < 2:
                return
            if raw_clean in seen_endpoints:
                return

            # Ignore noise and standard syntax fragments
            if raw_clean.startswith("//") and not raw_clean.startswith("//cdn"):
                return
            if any(raw_clean.lower().startswith(p) for p in ("mailto:", "javascript:", "tel:", "data:", "about:")):
                return

            if raw_clean.lower().startswith(("ws://", "wss://")):
                normalized = raw_clean
            else:
                normalized = UrlNormalizer.normalize(raw_clean, base_url=base_url)
            if not normalized or normalized in seen_endpoints:
                return
            seen_endpoints.add(normalized)

            cat = self._determine_category(raw_clean)
            dec = self._determine_scope(normalized)

            endpoints.append(ExtractedEndpoint(
                endpoint_id=f"ep_{uuid.uuid4().hex[:12]}",
                raw_reference=raw_clean,
                normalized_url=normalized,
                category=cat,
                source_script_url=source_script_url,
                line_number=line,
                discovery_method=method_type,
                confidence=conf,
                is_static=True,
                scope_decision=dec,
                is_reachable=None,
            ))

        # 5. Fetch, Axios, and HTTP Caller Calls (High Confidence)
        for m in FETCH_CALL_PATTERN.finditer(js_code):
            target = m.group("target").strip()
            line_no = js_code[:m.start()].count("\n") + 1
            add_candidate(target, DiscoveryMethod.STATIC_AST, ReferenceConfidence.HIGH, line_no)

        for m in XHR_OPEN_PATTERN.finditer(js_code):
            target = m.group("target").strip()
            line_no = js_code[:m.start()].count("\n") + 1
            add_candidate(target, DiscoveryMethod.STATIC_AST, ReferenceConfidence.HIGH, line_no)

        for m in WEBSOCKET_PATTERN.finditer(js_code):
            target = m.group("target").strip()
            line_no = js_code[:m.start()].count("\n") + 1
            add_candidate(target, DiscoveryMethod.STATIC_AST, ReferenceConfidence.CONFIRMED, line_no)

        # 6. General String Literal Endpoint Scanning
        for pat in API_PATH_PATTERNS:
            for m in re.finditer(pat, js_code):
                val = m.groupdict().get("path") or m.groupdict().get("url")
                if val:
                    line_no = js_code[:m.start()].count("\n") + 1
                    add_candidate(val, DiscoveryMethod.STATIC_REGEX, ReferenceConfidence.MEDIUM, line_no)

        return endpoints, dynamic_imports, workers, source_map_url
