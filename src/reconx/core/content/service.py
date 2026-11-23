"""ReconX Stage 28 — Content and Directory Discovery Service.

Central orchestrator for candidate generation, wildcard baseline assessment,
HTTP content probing, response classification, directory hierarchy reconstruction,
cross-stage correlation, and multi-format reporting.
"""

from __future__ import annotations

import asyncio
import csv
import io
import json
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import httpx

from reconx.core.content.adapters import (
    GobusterContentDiscoveryAdapter,
    NativeContentDiscoveryAdapter,
)
from reconx.core.content.classifier import ContentResponseClassifier
from reconx.core.content.correlation import ContentCorrelationEngine
from reconx.core.content.graph import ContentGraphAdapter
from reconx.core.content.hierarchy import DirectoryHierarchyBuilder
from reconx.core.content.models import (
    ContentComparisonReport,
    ContentDiscoveryConfig,
    ContentDiscoveryMode,
    ContentDiscoverySession,
    ContentObservation,
    ContentResource,
    DirectoryHierarchyNode,
    WordlistMetadataRecord,
)
from reconx.core.content.wildcard import WildcardDetector
from reconx.core.content.wordlist import ContentWordlistManager, CandidateGenerator
from reconx.core.crawler.models import CrawlConfig
from reconx.core.crawler.scope import ScopeValidator

logger = logging.getLogger("reconx.core.content.service")


class ContentDiscoveryService:
    """Master orchestrator for web directory and resource discovery."""

    PROFILES = {
        "conservative_discovery": {
            "name": "Conservative Content Discovery",
            "description": "Low-rate, bounded exploration suitable for sensitive or bandwidth-constrained targets.",
            "discovery_mode": ContentDiscoveryMode.DIRECTORY,
            "concurrency": 5,
            "max_candidates": 200,
            "timeout": 10.0,
            "rate_limit": 5,
            "wordlists": ["common_directories"],
            "detect_wildcards": True,
            "detect_soft_404": True,
        },
        "standard_discovery": {
            "name": "Standard Directory & File Discovery",
            "description": "Balanced exploration covering common directories, static files, and standard extensions.",
            "discovery_mode": ContentDiscoveryMode.DIRECTORY,
            "concurrency": 10,
            "max_candidates": 500,
            "timeout": 10.0,
            "rate_limit": 0,
            "wordlists": ["common_directories", "common_files"],
            "custom_extensions": ["html", "php", "js", "json", "txt"],
            "detect_wildcards": True,
            "detect_soft_404": True,
        },
        "extended_discovery": {
            "name": "Extended Web Structure Enumeration",
            "description": "Comprehensive enumeration combining directory, file, and known resource dictionaries.",
            "discovery_mode": ContentDiscoveryMode.TARGETED_PATH,
            "concurrency": 20,
            "max_candidates": 1500,
            "timeout": 15.0,
            "rate_limit": 0,
            "wordlists": ["common_directories", "common_files", "known_resources"],
            "custom_extensions": ["html", "php", "js", "json", "txt", "xml", "pdf", "bak"],
            "detect_wildcards": True,
            "detect_soft_404": True,
        },
        "file_focused_discovery": {
            "name": "File & Asset Focused Discovery",
            "description": "Probes specifically for publicly exposed files, scripts, documents, and backups.",
            "discovery_mode": ContentDiscoveryMode.FILE,
            "concurrency": 15,
            "max_candidates": 800,
            "timeout": 10.0,
            "wordlists": ["common_files"],
            "custom_extensions": ["html", "php", "txt", "json", "js", "env", "bak"],
            "detect_wildcards": True,
        },
        "directory_focused_discovery": {
            "name": "Directory Hierarchy Discovery",
            "description": "Explores URL directory trees, sub-paths, and admin/portal structures.",
            "discovery_mode": ContentDiscoveryMode.DIRECTORY,
            "concurrency": 10,
            "max_candidates": 600,
            "timeout": 10.0,
            "wordlists": ["common_directories"],
            "detect_wildcards": True,
        },
        "extension_focused_discovery": {
            "name": "Extension Matrix Discovery",
            "description": "Iterates dynamic server-side and client-side extensions against common path tokens.",
            "discovery_mode": ContentDiscoveryMode.EXTENSION,
            "concurrency": 15,
            "max_candidates": 1000,
            "timeout": 10.0,
            "custom_extensions": ["php", "asp", "aspx", "jsp", "html", "js", "json"],
            "wordlists": ["common_directories"],
            "detect_wildcards": True,
        },
        "known_resource_discovery": {
            "name": "Known Resource & Standards Sweep",
            "description": "Rapidly checks documented RFC/standards-based paths (robots.txt, security.txt, sitemaps).",
            "discovery_mode": ContentDiscoveryMode.KNOWN_RESOURCE,
            "concurrency": 5,
            "max_candidates": 50,
            "timeout": 8.0,
            "wordlists": ["known_resources"],
            "detect_wildcards": False,
        },
        "api_content_discovery": {
            "name": "API & Service Endpoint Discovery",
            "description": "Focused discovery targeting REST, GraphQL, OpenAPI, and versioned service paths.",
            "discovery_mode": ContentDiscoveryMode.TARGETED_PATH,
            "concurrency": 10,
            "max_candidates": 300,
            "timeout": 10.0,
            "custom_paths": ["/api", "/v1", "/v2", "/graphql", "/swagger.json", "/openapi.json", "/docs"],
            "wordlists": ["common_directories"],
            "detect_wildcards": True,
        },
        "fast_bounded_discovery": {
            "name": "Fast Bounded Snapshot",
            "description": "High-concurrency, short-budget probe for rapid attack surface verification.",
            "concurrency": 25,
            "max_candidates": 150,
            "timeout": 5.0,
            "wordlists": ["common_directories"],
            "detect_wildcards": True,
        },
        "user_customized_discovery": {
            "name": "User-Customized Content Discovery",
            "description": "Fully customizable discovery profile driven by user-supplied wordlists and parameters.",
            "discovery_mode": ContentDiscoveryMode.CUSTOM_CANDIDATE,
            "concurrency": 10,
            "max_candidates": 1000,
            "timeout": 10.0,
            "wordlists": ["common_directories"],
            "detect_wildcards": True,
        },
    }

    def __init__(self):
        self.wordlist_manager = ContentWordlistManager()
        self._sessions: Dict[str, ContentDiscoverySession] = {}
        self._observations: Dict[str, List[ContentObservation]] = {}
        self._resources: Dict[str, List[ContentResource]] = {}
        self._hierarchies: Dict[str, DirectoryHierarchyNode] = {}
        self._comparisons: Dict[str, ContentComparisonReport] = {}

    def get_profiles(self) -> Dict[str, Dict[str, Any]]:
        """Return available configuration profiles."""
        return self.PROFILES

    def create_config_from_profile(self, target: str, profile_name: str, **overrides) -> ContentDiscoveryConfig:
        """Construct a validated ContentDiscoveryConfig from a named profile."""
        profile = self.PROFILES.get(profile_name, self.PROFILES["standard_discovery"]).copy()
        profile.pop("name", None)
        profile.pop("description", None)

        kwargs = {"target": target}
        kwargs.update(profile)
        kwargs.update(overrides)

        return ContentDiscoveryConfig(**kwargs)

    async def discover_content(self, config: ContentDiscoveryConfig) -> ContentDiscoverySession:
        """Execute full content discovery workflow within authorized scope."""
        start_time = datetime.now(timezone.utc)
        start_perf = time.perf_counter()
        session_id = f"cont_{uuid.uuid4().hex[:12]}"

        session = ContentDiscoverySession(
            session_id=session_id,
            target=config.target,
            config=config,
            start_time=start_time,
            status="running",
        )
        self._sessions[session_id] = session

        # Pre-flight Scope & Anti-SSRF Validation
        target_norm = config.target if config.target.startswith(("http://", "https://")) else f"https://{config.target}"
        crawl_cfg = CrawlConfig(target=target_norm, allow_private=config.allow_private)
        scope_validator = ScopeValidator(crawl_cfg)
        in_scope, _ = scope_validator.evaluate(target_norm)
        if not in_scope and not config.allow_private:
            session.status = "failed"
            session.errors.append(f"Target {config.target} rejected by scope validation or anti-SSRF policy.")
            session.duration_seconds = time.perf_counter() - start_perf
            session.end_time = datetime.now(timezone.utc)
            return session

        # 1. Candidate Generation
        candidates = CandidateGenerator.generate_candidates(config, self.wordlist_manager)
        session.candidates_generated = len(candidates)

        observations: List[ContentObservation] = []
        async with httpx.AsyncClient(timeout=config.timeout, verify=False) as client:
            # 2. Wildcard & Soft-404 Baseline Assessment
            baseline_fp = None
            is_wildcard = False
            if config.detect_wildcards or config.detect_soft_404:
                wc_ev, soft_ev, b_fp = await WildcardDetector.evaluate_target(target_norm, client)
                session.wildcard_evidence = wc_ev
                session.soft_404_evidence = soft_ev
                baseline_fp = b_fp
                if wc_ev.detected_confidence in ("confirmed_wildcard", "probable_wildcard"):
                    is_wildcard = True

            # 3. Candidate Probing
            if config.tool_name == "gobuster" and shutil.which("gobuster"):
                fb_wordlist = self.wordlist_manager.get_wordlist("common_directories")
                w_path = fb_wordlist.file_path if fb_wordlist and not fb_wordlist.is_builtin else "/tmp/common_dirs.txt"
                if not os.path.exists(w_path):
                    with open(w_path, "w") as f:
                        f.write("\n".join(CandidateGenerator.generate_candidates(config, self.wordlist_manager)[0].path for _ in range(1)))
                observations = await GobusterContentDiscoveryAdapter.execute_gobuster(config, w_path)
            else:
                observations = await NativeContentDiscoveryAdapter.execute_discovery(
                    config=config,
                    candidates=candidates,
                    client=client,
                    baseline_fp=baseline_fp,
                    is_wildcard_active=is_wildcard,
                )

        session.requests_sent = len(observations)

        # Count soft-404 and wildcard occurrences
        soft_count = sum(1 for o in observations if o.is_soft_404)
        wc_count = sum(1 for o in observations if o.is_wildcard)
        session.soft_404_count = soft_count
        session.wildcard_count = wc_count

        # Assign session_id
        for o in observations:
            o.session_id = session_id

        self._observations[session_id] = observations

        # 4. Aggregate Content Resources
        resources: List[ContentResource] = []
        for obs in observations:
            if obs.status_code in (200, 204, 301, 302, 307, 401, 403) and not obs.is_soft_404 and not obs.is_wildcard:
                ext = None
                if "." in obs.path and not obs.path.endswith("/"):
                    ext = obs.path.split(".")[-1].lower()

                resources.append(
                    ContentResource(
                        resource_id=f"res_{uuid.uuid4().hex[:12]}",
                        session_id=session_id,
                        canonical_url=obs.normalized_url,
                        hostname=obs.hostname,
                        path=obs.path,
                        depth=obs.path.strip("/").count("/") + 1 if obs.path.strip("/") else 1,
                        is_directory=obs.path.endswith("/"),
                        file_extension=ext,
                        resource_category=obs.resource_category,
                        status_code=obs.status_code,
                        content_length=obs.content_length,
                        content_type=obs.content_type,
                    )
                )

        session.resources_discovered = len(resources)
        self._resources[session_id] = resources

        # 5. Directory Hierarchy Reconstruction
        if config.extract_hierarchy:
            hierarchy = DirectoryHierarchyBuilder.build_tree(observations)
            self._hierarchies[session_id] = hierarchy

        # 6. Network Topology Graph Projection
        ContentGraphAdapter.project_to_topology(config.target, observations)

        # Finalize Session
        session.duration_seconds = time.perf_counter() - start_perf
        session.end_time = datetime.now(timezone.utc)
        session.status = "completed"
        session.summary = {
            "target": config.target,
            "candidates_generated": session.candidates_generated,
            "requests_sent": session.requests_sent,
            "resources_discovered": session.resources_discovered,
            "soft_404_count": session.soft_404_count,
            "wildcard_count": session.wildcard_count,
            "duration_seconds": round(session.duration_seconds, 3),
        }

        return session

    def get_session(self, session_id: str) -> Optional[ContentDiscoverySession]:
        """Retrieve discovery session by identifier."""
        return self._sessions.get(session_id)

    def get_observations(self, session_id: str) -> List[ContentObservation]:
        """Retrieve raw observations for session."""
        return self._observations.get(session_id, [])

    def get_resources(self, session_id: str) -> List[ContentResource]:
        """Retrieve discovered resource entities for session."""
        return self._resources.get(session_id, [])

    def get_hierarchy(self, session_id: str) -> Optional[DirectoryHierarchyNode]:
        """Retrieve reconstructed directory tree for session."""
        return self._hierarchies.get(session_id)

    def compare_content(
        self,
        session_id: str,
        crawl_session_id: Optional[str] = None,
        archive_session_id: Optional[str] = None,
    ) -> ContentComparisonReport:
        """Compare session discoveries against live crawls and historical archives."""
        obs = self._observations.get(session_id, [])
        session = self._sessions.get(session_id)
        target = session.target if session else "unknown"

        report = ContentCorrelationEngine.compare_observations(
            session_id=session_id,
            target=target,
            observations=obs,
            crawl_session_id=crawl_session_id,
            archive_session_id=archive_session_id,
        )
        self._comparisons[session_id] = report
        return report

    def export_results(self, session_id: str, format: str = "json") -> str:
        """Export content discovery results in requested format."""
        session = self._sessions.get(session_id)
        if not session:
            return ""

        observations = self._observations.get(session_id, [])
        resources = self._resources.get(session_id, [])
        hierarchy = self._hierarchies.get(session_id)

        fmt = format.lower()
        if fmt == "json":
            return json.dumps(
                {
                    "session": session.model_dump(mode="json"),
                    "resources": [r.model_dump(mode="json") for r in resources],
                    "hierarchy": hierarchy.model_dump(mode="json") if hierarchy else None,
                },
                indent=2,
            )

        if fmt == "jsonl":
            lines = [json.dumps({"type": "session", "data": session.model_dump(mode="json")})]
            for r in resources:
                lines.append(json.dumps({"type": "resource", "data": r.model_dump(mode="json")}))
            return "\n".join(lines)

        if fmt == "csv":
            out = io.StringIO()
            writer = csv.writer(out)
            writer.writerow(["Path", "Status", "Content-Type", "Length", "Category", "URL"])
            for r in resources:
                writer.writerow([r.path, r.status_code, r.content_type, r.content_length, r.resource_category.value, r.canonical_url])
            return out.getvalue()

        if fmt == "markdown":
            lines = [
                f"# ReconX Content Discovery Report: {session.target}",
                f"**Session ID:** `{session.session_id}` | **Status:** {session.status}",
                f"**Resources Discovered:** {len(resources)} | **Duration:** {session.duration_seconds:.2f}s\n",
                "## Discovered Web Resources\n",
                "| Path | Status | MIME Type | Size | Category |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
            for r in resources[:100]:
                lines.append(f"| `{r.path}` | {r.status_code} | {r.content_type or 'N/A'} | {r.content_length}B | {r.resource_category.value} |")
            return "\n".join(lines)

        if fmt == "html":
            rows = "".join(
                f"<tr><td><code>{r.path}</code></td><td>{r.status_code}</td><td>{r.content_type}</td><td>{r.content_length}</td><td>{r.resource_category.value}</td></tr>"
                for r in resources[:100]
            )
            return f"""<!DOCTYPE html>
<html>
<head><title>ReconX Content Discovery - {session.target}</title><style>body{{font-family:sans-serif;margin:2rem;}}table{{border-collapse:collapse;width:100%;}}th,td{{border:1px solid #ccc;padding:8px;text-align:left;}}th{{background:#f4f4f4;}}</style></head>
<body>
<h1>ReconX Content Discovery: {session.target}</h1>
<p>Session: {session.session_id} | Status: {session.status} | Discovered: {len(resources)}</p>
<table>
<thead><tr><th>Path</th><th>Status</th><th>MIME</th><th>Size</th><th>Category</th></tr></thead>
<tbody>{rows}</tbody>
</table>
</body></html>"""

        return ""


content_discovery_service = ContentDiscoveryService()
