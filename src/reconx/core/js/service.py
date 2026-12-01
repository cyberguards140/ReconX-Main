"""ReconX Stage 26 — Master JavaScript Intelligence Orchestration Service.

Central singleton orchestrator coordinating script discovery, static AST extraction,
route analysis, framework fingerprinting, source map auditing, worker tracking,
and multi-format reporting.
"""

from __future__ import annotations

import asyncio
import csv
import hashlib
import io
import json
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlsplit

import httpx

from reconx.core.crawler.normalizer import UrlNormalizer
from reconx.core.crawler.scope import ScopeValidator
from reconx.core.crawler.models import CrawlConfig
from reconx.core.js.framework import FrameworkFingerprintEngine
from reconx.core.js.history import JsHistoryEngine
from reconx.core.js.models import (
    ClientSideRoute,
    DiscoveryMethod,
    DynamicImportReference,
    EndpointCategory,
    ExtractedEndpoint,
    FrameworkObservation,
    JavaScriptAsset,
    JavaScriptRelationship,
    JsAnalysisSession,
    JsCrawlConfig,
    JsHistoricalDiff,
    ScriptType,
    SourceMapObservation,
    SpaArchitectureObservation,
    WorkerObservation,
)
from reconx.core.js.parser import StaticJavaScriptParser
from reconx.core.js.routes import FrontendRouteExtractor
from reconx.core.js.sourcemap import SourceMapIntelligenceEngine

logger = logging.getLogger("reconx.core.js.service")


class JavaScriptIntelligenceService:
    """Master service managing client-side application intelligence and analysis."""

    PROFILES: Dict[str, Dict[str, Any]] = {
        "static_js_discovery": {
            "name": "Static JavaScript Discovery",
            "description": "Analyzes discovered JavaScript files for endpoints, imports, and framework signatures.",
            "max_scripts": 30,
            "extract_routes": True,
            "detect_frameworks": True,
            "extract_source_maps": True,
            "collect_source_maps": False,
            "discover_workers": True,
            "enable_runtime_observation": False,
        },
        "url_reference_extraction": {
            "name": "URL Reference Extraction",
            "description": "Deep extraction of API paths, WebSocket routes, and endpoints from client bundles.",
            "max_scripts": 50,
            "extract_routes": False,
            "detect_frameworks": True,
            "extract_source_maps": False,
            "collect_source_maps": False,
            "discover_workers": False,
            "enable_runtime_observation": False,
        },
        "frontend_route_discovery": {
            "name": "Frontend Route Discovery",
            "description": "Maps client-side SPA routing tables, dynamic parameter paths, and navigation components.",
            "max_scripts": 40,
            "extract_routes": True,
            "detect_frameworks": True,
            "extract_source_maps": False,
            "collect_source_maps": False,
            "discover_workers": False,
            "enable_runtime_observation": False,
        },
        "framework_fingerprinting": {
            "name": "Framework Fingerprinting",
            "description": "Identifies React, Vue, Next.js, Angular, Svelte, Vite, and Webpack footprints.",
            "max_scripts": 20,
            "extract_routes": False,
            "detect_frameworks": True,
            "extract_source_maps": False,
            "collect_source_maps": False,
            "discover_workers": False,
            "enable_runtime_observation": False,
        },
        "resource_graph_mapping": {
            "name": "Resource Graph Mapping",
            "description": "Constructs relational graph connecting web pages, script bundles, and API endpoints.",
            "max_scripts": 50,
            "extract_routes": True,
            "detect_frameworks": True,
            "extract_source_maps": True,
            "collect_source_maps": False,
            "discover_workers": True,
            "enable_runtime_observation": False,
        },
        "sourcemap_reference_discovery": {
            "name": "Source Map Reference Discovery",
            "description": "Detects sourceMappingURL references across scripts without downloading full maps.",
            "max_scripts": 50,
            "extract_routes": False,
            "detect_frameworks": False,
            "extract_source_maps": True,
            "collect_source_maps": False,
            "discover_workers": False,
            "enable_runtime_observation": False,
        },
        "controlled_sourcemap_collection": {
            "name": "Controlled Source Map Collection",
            "description": "Safely fetches authorized source maps and extracts original project file trees.",
            "max_scripts": 25,
            "extract_routes": False,
            "detect_frameworks": False,
            "extract_source_maps": True,
            "collect_source_maps": True,
            "discover_workers": False,
            "enable_runtime_observation": False,
        },
        "worker_discovery": {
            "name": "Worker & Service Worker Discovery",
            "description": "Discovers Web Worker, SharedWorker, and Service Worker background registrations.",
            "max_scripts": 30,
            "extract_routes": False,
            "detect_frameworks": False,
            "extract_source_maps": False,
            "collect_source_maps": False,
            "discover_workers": True,
            "enable_runtime_observation": False,
        },
        "comprehensive_client_side": {
            "name": "Comprehensive Client-Side Discovery",
            "description": "Exhaustive discovery across all static JavaScript intelligence categories.",
            "max_scripts": 100,
            "extract_routes": True,
            "detect_frameworks": True,
            "extract_source_maps": True,
            "collect_source_maps": False,
            "discover_workers": True,
            "enable_runtime_observation": False,
        },
    }

    def __init__(self):
        self._sessions: Dict[str, JsAnalysisSession] = {}
        self._assets: Dict[str, List[JavaScriptAsset]] = {}
        self._endpoints: Dict[str, List[ExtractedEndpoint]] = {}
        self._routes: Dict[str, List[ClientSideRoute]] = {}
        self._frameworks: Dict[str, List[FrameworkObservation]] = {}
        self._workers: Dict[str, List[WorkerObservation]] = {}
        self._sourcemaps: Dict[str, List[SourceMapObservation]] = {}
        self._relationships: Dict[str, List[JavaScriptRelationship]] = {}

    def get_profiles(self) -> Dict[str, Dict[str, Any]]:
        """Return available configuration profiles."""
        return self.PROFILES

    def create_config_from_profile(self, target: str, profile_name: str, **overrides) -> JsCrawlConfig:
        """Create a JsCrawlConfig from profile name."""
        profile = self.PROFILES.get(profile_name, self.PROFILES["static_js_discovery"]).copy()
        profile.pop("name", None)
        profile.pop("description", None)

        kwargs = {"target": target}
        kwargs.update(profile)
        kwargs.update(overrides)

        return JsCrawlConfig(**kwargs)

    async def analyze_target(self, config: JsCrawlConfig) -> JsAnalysisSession:
        """Execute a full client-side discovery sweep on the target."""
        start_time = datetime.now(timezone.utc)
        start_perf = time.perf_counter()
        session_id = f"js_{uuid.uuid4().hex[:12]}"

        # Initialize scope validator
        crawl_cfg = CrawlConfig(target=config.target, allow_private=config.allow_private)
        scope_validator = ScopeValidator(crawl_cfg)
        parser = StaticJavaScriptParser(scope_validator)

        assets_list: List[JavaScriptAsset] = []
        endpoints_list: List[ExtractedEndpoint] = []
        routes_list: List[ClientSideRoute] = []
        frameworks_list: List[FrameworkObservation] = []
        workers_list: List[WorkerObservation] = []
        sourcemaps_list: List[SourceMapObservation] = []
        relationships_list: List[JavaScriptRelationship] = []

        seen_script_urls = set()

        target_norm = UrlNormalizer.normalize(config.target)
        if not target_norm:
            session = JsAnalysisSession(
                session_id=session_id,
                target=config.target,
                config=config,
                status="failed",
                duration_seconds=0.0,
            )
            self._sessions[session_id] = session
            return session

        async with httpx.AsyncClient(timeout=config.timeout, verify=False) as client:
            # 1. Fetch Root Page HTML
            try:
                resp = await client.get(target_norm)
                root_html = resp.text
            except Exception as e:
                logger.debug(f"Failed to fetch target {target_norm}: {e}")
                root_html = ""

            # Check root page for inline scripts and script references
            if root_html:
                from bs4 import BeautifulSoup
                try:
                    soup = BeautifulSoup(root_html, "lxml")
                except Exception:
                    soup = BeautifulSoup(root_html, "html.parser")

                # Detect frameworks from root HTML
                if config.detect_frameworks:
                    html_fws = FrameworkFingerprintEngine.fingerprint(root_html, target_norm)
                    frameworks_list.extend(html_fws)

                # Collect inline scripts
                if config.parse_inline_scripts:
                    for idx, script_tag in enumerate(soup.find_all("script")):
                        if not script_tag.get("src") and script_tag.string:
                            code = script_tag.string.strip()
                            if len(code) > 20:
                                asset_id = f"inline_{idx+1}"
                                asset = JavaScriptAsset(
                                    asset_id=asset_id,
                                    url=f"{target_norm}#inline-{idx+1}",
                                    normalized_url=f"{target_norm}#inline-{idx+1}",
                                    parent_page_url=target_norm,
                                    script_type=ScriptType.INLINE,
                                    size_bytes=len(code),
                                    content_hash=hashlib.sha256(code.encode()).hexdigest(),
                                    is_inline=True,
                                )
                                assets_list.append(asset)

                                eps, _, wrks, smap = parser.extract_endpoints_and_resources(
                                    code, asset.url, target_norm
                                )
                                endpoints_list.extend(eps)
                                workers_list.extend(wrks)

                                if config.extract_routes:
                                    rts = FrontendRouteExtractor.extract_routes(code, asset.url, target_norm)
                                    routes_list.extend(rts)

                # Collect external scripts
                for script_tag in soup.find_all("script", src=True):
                    src = script_tag["src"].strip()
                    norm_src = UrlNormalizer.normalize(src, base_url=target_norm)
                    if norm_src and norm_src not in seen_script_urls:
                        seen_script_urls.add(norm_src)
                        # Scope check
                        in_scope, _ = scope_validator.evaluate(norm_src)
                        if in_scope or config.allowed_hosts:
                            # Schedule download
                            pass

            # 2. Fetch and Analyze External Scripts (Bounded)
            scripts_to_fetch = list(seen_script_urls)[: config.max_scripts]

            for s_url in scripts_to_fetch:
                try:
                    s_resp = await client.get(s_url)
                    if s_resp.status_code != 200:
                        continue
                    js_code = s_resp.text[: config.max_script_size_bytes]

                    asset_id = f"js_{uuid.uuid4().hex[:12]}"
                    asset = JavaScriptAsset(
                        asset_id=asset_id,
                        url=s_url,
                        normalized_url=s_url,
                        parent_page_url=target_norm,
                        script_type=ScriptType.EXTERNAL,
                        status_code=s_resp.status_code,
                        size_bytes=len(js_code),
                        content_hash=hashlib.sha256(js_code.encode()).hexdigest(),
                        is_inline=False,
                    )
                    assets_list.append(asset)

                    # Framework Detection
                    if config.detect_frameworks:
                        fws = FrameworkFingerprintEngine.fingerprint(js_code, s_url)
                        frameworks_list.extend(fws)

                    # Endpoint & Resource Extraction
                    eps, imports, wrks, smap_url = parser.extract_endpoints_and_resources(
                        js_code, s_url, target_norm
                    )
                    endpoints_list.extend(eps)
                    workers_list.extend(wrks)

                    # Route Extraction
                    if config.extract_routes:
                        rts = FrontendRouteExtractor.extract_routes(js_code, s_url, target_norm)
                        routes_list.extend(rts)

                    # Source Map Handling
                    if smap_url and config.extract_source_maps:
                        asset.has_source_map = True
                        asset.source_map_url = smap_url

                        if config.collect_source_maps:
                            sm_obs = await SourceMapIntelligenceEngine.collect_source_map(
                                smap_url, s_url, client, scope_validator
                            )
                            if sm_obs:
                                sourcemaps_list.append(sm_obs)
                        else:
                            sourcemaps_list.append(SourceMapObservation(
                                source_map_id=f"smap_{uuid.uuid4().hex[:12]}",
                                source_script_url=s_url,
                                source_map_url=smap_url,
                                is_collected=False,
                            ))

                    # Map Relationships
                    relationships_list.append(JavaScriptRelationship(
                        source_id=target_norm,
                        source_type="page",
                        target_id=s_url,
                        target_type="script",
                        relationship_type="references_script",
                    ))
                    for ep in eps:
                        relationships_list.append(JavaScriptRelationship(
                            source_id=s_url,
                            source_type="script",
                            target_id=ep.normalized_url,
                            target_type="endpoint",
                            relationship_type="calls_endpoint",
                        ))

                except Exception as e:
                    logger.debug(f"Error analyzing script {s_url}: {e}")

            # 3. Classify SPA Architecture
            spa_arch = FrameworkFingerprintEngine.classify_architecture(
                target=target_norm,
                frameworks=frameworks_list,
                routes_count=len(routes_list),
                endpoints_count=len(endpoints_list),
                raw_html=root_html,
            )

        duration_sec = round(time.perf_counter() - start_perf, 2)
        fw_names = sorted(list({f.framework.value for f in frameworks_list}))

        session = JsAnalysisSession(
            session_id=session_id,
            target=config.target,
            config=config,
            status="completed",
            start_time=start_time,
            end_time=datetime.now(timezone.utc),
            duration_seconds=duration_sec,
            scripts_discovered=len(seen_script_urls),
            scripts_analyzed=len(assets_list),
            endpoints_discovered=len(endpoints_list),
            routes_discovered=len(routes_list),
            workers_discovered=len(workers_list),
            sourcemaps_discovered=len(sourcemaps_list),
            frameworks_identified=fw_names,
            architecture=spa_arch,
        )

        # Cache session data
        self._sessions[session_id] = session
        self._assets[session_id] = assets_list
        self._endpoints[session_id] = endpoints_list
        self._routes[session_id] = routes_list
        self._frameworks[session_id] = frameworks_list
        self._workers[session_id] = workers_list
        self._sourcemaps[session_id] = sourcemaps_list
        self._relationships[session_id] = relationships_list

        return session

    def get_session(self, session_id: str) -> Optional[JsAnalysisSession]:
        """Retrieve analysis session by ID."""
        return self._sessions.get(session_id)

    def get_assets(self, session_id: str) -> List[JavaScriptAsset]:
        """Retrieve script assets for a session."""
        return self._assets.get(session_id, [])

    def get_endpoints(self, session_id: str) -> List[ExtractedEndpoint]:
        """Retrieve extracted endpoints for a session."""
        return self._endpoints.get(session_id, [])

    def get_routes(self, session_id: str) -> List[ClientSideRoute]:
        """Retrieve SPA routes for a session."""
        return self._routes.get(session_id, [])

    def get_frameworks(self, session_id: str) -> List[FrameworkObservation]:
        """Retrieve framework detections for a session."""
        return self._frameworks.get(session_id, [])

    def get_workers(self, session_id: str) -> List[WorkerObservation]:
        """Retrieve worker registrations for a session."""
        return self._workers.get(session_id, [])

    def get_sourcemaps(self, session_id: str) -> List[SourceMapObservation]:
        """Retrieve source map observations for a session."""
        return self._sourcemaps.get(session_id, [])

    def get_relationships(self, session_id: str) -> List[JavaScriptRelationship]:
        """Retrieve graph relationships for a session."""
        return self._relationships.get(session_id, [])

    def compare_sessions(self, session_a_id: str, session_b_id: str) -> JsHistoricalDiff:
        """Compute differential delta between two analysis runs."""
        s_a = self.get_session(session_a_id)
        s_b = self.get_session(session_b_id)
        target = s_b.target if s_b else (s_a.target if s_a else "target")

        return JsHistoryEngine.compare_sessions(
            session_a_id=session_a_id,
            session_b_id=session_b_id,
            target=target,
            scripts_a=self.get_assets(session_a_id),
            scripts_b=self.get_assets(session_b_id),
            endpoints_a=self.get_endpoints(session_a_id),
            endpoints_b=self.get_endpoints(session_b_id),
            routes_a=self.get_routes(session_a_id),
            routes_b=self.get_routes(session_b_id),
            frameworks_a=self.get_frameworks(session_a_id),
            frameworks_b=self.get_frameworks(session_b_id),
        )

    def export_session(self, session_id: str, export_format: str = "json") -> str:
        """Export session results to JSON, JSONL, CSV, Markdown, or HTML."""
        session = self.get_session(session_id)
        if not session:
            return ""

        assets = self.get_assets(session_id)
        endpoints = self.get_endpoints(session_id)
        routes = self.get_routes(session_id)
        frameworks = self.get_frameworks(session_id)
        workers = self.get_workers(session_id)
        sourcemaps = self.get_sourcemaps(session_id)

        fmt = export_format.lower().strip()

        if fmt == "json":
            payload = {
                "session": session.model_dump(mode="json"),
                "assets": [a.model_dump(mode="json") for a in assets],
                "endpoints": [e.model_dump(mode="json") for e in endpoints],
                "routes": [r.model_dump(mode="json") for r in routes],
                "frameworks": [f.model_dump(mode="json") for f in frameworks],
                "workers": [w.model_dump(mode="json") for w in workers],
                "sourcemaps": [s.model_dump(mode="json") for s in sourcemaps],
            }
            return json.dumps(payload, indent=2)

        elif fmt == "jsonl":
            lines = [json.dumps({"type": "session", "data": session.model_dump(mode="json")})]
            for a in assets:
                lines.append(json.dumps({"type": "asset", "data": a.model_dump(mode="json")}))
            for e in endpoints:
                lines.append(json.dumps({"type": "endpoint", "data": e.model_dump(mode="json")}))
            for r in routes:
                lines.append(json.dumps({"type": "route", "data": r.model_dump(mode="json")}))
            return "\n".join(lines)

        elif fmt == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["type", "id", "url_or_path", "category_or_type", "source_script"])
            for a in assets:
                writer.writerow(["asset", a.asset_id, a.normalized_url, a.script_type.value, a.parent_page_url])
            for e in endpoints:
                writer.writerow(["endpoint", e.endpoint_id, e.normalized_url, e.category.value, e.source_script_url])
            for r in routes:
                writer.writerow(["route", r.route_id, r.path_pattern, r.framework.value, r.source_script_url])
            return buf.getvalue()

        elif fmt == "markdown":
            md = [
                f"# ReconX JavaScript Intelligence Report: {session.target}",
                f"",
                f"- **Session ID:** `{session.session_id}`",
                f"- **Architecture:** `{session.architecture.architecture_type.value if session.architecture else 'Unknown'}`",
                f"- **Duration:** `{session.duration_seconds}s`",
                f"- **Scripts Analyzed:** `{session.scripts_analyzed}`",
                f"- **API Endpoints Discovered:** `{session.endpoints_discovered}`",
                f"- **SPA Routes Discovered:** `{session.routes_discovered}`",
                f"- **Frameworks Identified:** `{', '.join(session.frameworks_identified) or 'None'}`",
                f"",
                f"## Discovered Endpoints (Sample)",
                f"| Category | Endpoint | Confidence | Source Script |",
                f"| :--- | :--- | :--- | :--- |",
            ]
            for ep in endpoints[:25]:
                md.append(f"| `{ep.category.value}` | `{ep.normalized_url}` | `{ep.confidence.value}` | `{ep.source_script_url[:40]}` |")

            if routes:
                md.extend([
                    f"",
                    f"## Client-Side SPA Routes (Sample)",
                    f"| Path Pattern | Framework | Dynamic Segments |",
                    f"| :--- | :--- | :--- |",
                ])
                for rt in routes[:20]:
                    dyn = ", ".join(rt.dynamic_segments) or "None"
                    md.append(f"| `{rt.path_pattern}` | `{rt.framework.value}` | `{dyn}` |")

            return "\n".join(md)

        elif fmt == "html":
            rows = ""
            for ep in endpoints[:50]:
                rows += f"<tr><td>{ep.category.value}</td><td>{ep.normalized_url}</td><td>{ep.confidence.value}</td></tr>\n"
            return f"""<!DOCTYPE html>
<html>
<head><title>ReconX JS Intel: {session.target}</title><style>body{{font-family:sans-serif;padding:20px;}}table{{border-collapse:collapse;width:100%;}}th,td{{border:1px solid #ddd;padding:8px;}}</style></head>
<body>
<h1>Client-Side Intelligence: {session.target}</h1>
<p>Session: {session.session_id} | Endpoints: {session.endpoints_discovered} | Routes: {session.routes_discovered}</p>
<table><tr><th>Category</th><th>Endpoint</th><th>Confidence</th></tr>
{rows}
</table></body></html>"""

        return ""


js_intelligence_service = JavaScriptIntelligenceService()
