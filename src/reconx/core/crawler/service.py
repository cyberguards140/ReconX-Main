"""ReconX Stage 25 — Master Crawling Orchestration Service.

Central singleton orchestrator coordinating crawl profiles, active execution sessions,
historical comparisons, multi-format reporting, and database persistence.
"""

from __future__ import annotations

import csv
import io
import json
import logging
from typing import Any, Dict, List, Optional

from reconx.core.crawler.engine import CrawlerEngine
from reconx.core.crawler.history import CrawlHistoryEngine
from reconx.core.crawler.models import (
    CrawlComparison,
    CrawlConfig,
    CrawlSession,
    CrawlStrategy,
    DiscoveredResource,
    FormMetadata,
    LinkObservation,
    QueryHandlingPolicy,
    ResourceCategory,
    RobotsTxtObservation,
    ScopeRuleType,
    SitemapObservation,
)

logger = logging.getLogger("reconx.core.crawler.service")


class CrawlService:
    """Master crawl management service."""

    PROFILES: Dict[str, Dict[str, Any]] = {
        "minimal_metadata": {
            "name": "Minimal Metadata Crawl",
            "description": "Shallow reconnaissance capturing root page metadata and direct references only.",
            "max_depth": 1,
            "max_urls": 25,
            "max_urls_per_host": 25,
            "collect_static": False,
            "collect_scripts": False,
            "collect_forms": False,
            "parse_robots": True,
            "parse_sitemaps": False,
        },
        "standard_discovery": {
            "name": "Standard Discovery Crawl",
            "description": "Standard reconnaissance mapping pages, links, forms, and static references.",
            "max_depth": 3,
            "max_urls": 200,
            "max_urls_per_host": 50,
            "collect_static": True,
            "collect_scripts": True,
            "collect_forms": True,
            "parse_robots": True,
            "parse_sitemaps": True,
        },
        "deep_site_crawl": {
            "name": "Deep Authorized Site Crawl",
            "description": "Extensive depth-first or breadth-first asset enumeration for authorized domains.",
            "max_depth": 5,
            "max_urls": 500,
            "max_urls_per_host": 100,
            "collect_static": True,
            "collect_scripts": True,
            "collect_forms": True,
            "parse_robots": True,
            "parse_sitemaps": True,
        },
        "static_discovery": {
            "name": "Static Resource Discovery",
            "description": "Focuses on static assets, media, fonts, and stylesheets.",
            "max_depth": 2,
            "max_urls": 150,
            "collect_static": True,
            "collect_scripts": False,
            "collect_forms": False,
            "parse_robots": False,
            "parse_sitemaps": False,
        },
        "js_css_discovery": {
            "name": "JavaScript & CSS Reference Collection",
            "description": "Discovers client-side bundles, stylesheets, and module references.",
            "max_depth": 2,
            "max_urls": 150,
            "collect_static": False,
            "collect_scripts": True,
            "collect_forms": False,
            "parse_robots": False,
            "parse_sitemaps": False,
        },
        "sitemap_assisted": {
            "name": "Sitemap-Assisted Discovery",
            "description": "Crawls endpoints extracted from sitemap.xml files.",
            "max_depth": 2,
            "max_urls": 300,
            "parse_robots": False,
            "parse_sitemaps": True,
        },
        "robots_assisted": {
            "name": "Robots-Assisted Discovery",
            "description": "Collects robots.txt rules, declared sitemaps, and allowed root paths.",
            "max_depth": 1,
            "max_urls": 50,
            "parse_robots": True,
            "parse_sitemaps": False,
        },
        "inventory_refresh": {
            "name": "URL Inventory Refresh",
            "description": "Quick re-verification of previously discovered endpoints.",
            "max_depth": 1,
            "max_urls": 50,
            "query_handling": QueryHandlingPolicy.NORMALIZE_ORDER,
        },
        "historical_comparison": {
            "name": "Historical Comparison Crawl",
            "description": "Repeatable crawl configured for differential comparison against earlier sweeps.",
            "max_depth": 3,
            "max_urls": 200,
        },
    }

    def __init__(self):
        self._engines: Dict[str, CrawlerEngine] = {}
        self._sessions: Dict[str, CrawlSession] = {}
        self._resources: Dict[str, List[DiscoveredResource]] = {}
        self._links: Dict[str, List[LinkObservation]] = {}
        self._forms: Dict[str, List[FormMetadata]] = {}
        self._robots: Dict[str, RobotsTxtObservation] = {}
        self._sitemaps: Dict[str, List[SitemapObservation]] = {}

    def get_profiles(self) -> Dict[str, Dict[str, Any]]:
        """Return available crawl configuration profiles."""
        return self.PROFILES

    def create_config_from_profile(self, target: str, profile_name: str, **overrides) -> CrawlConfig:
        """Create a CrawlConfig from a named profile with optional overrides."""
        profile = self.PROFILES.get(profile_name, self.PROFILES["standard_discovery"]).copy()
        profile.pop("name", None)
        profile.pop("description", None)

        kwargs = {"target": target}
        kwargs.update(profile)
        kwargs.update(overrides)

        return CrawlConfig(**kwargs)

    async def execute_crawl(self, config: CrawlConfig) -> CrawlSession:
        """Instantiate and run a crawling session synchronously/asynchronously."""
        engine = CrawlerEngine(config)
        session_id = engine.session_id
        self._engines[session_id] = engine

        (
            session,
            resources,
            links,
            forms,
            robots,
            sitemaps,
        ) = await engine.crawl()

        # Cache session data
        self._sessions[session_id] = session
        self._resources[session_id] = resources
        self._links[session_id] = links
        self._forms[session_id] = forms
        if robots:
            self._robots[session_id] = robots
        self._sitemaps[session_id] = sitemaps

        return session

    def get_session(self, session_id: str) -> Optional[CrawlSession]:
        """Retrieve crawl session by ID."""
        return self._sessions.get(session_id)

    def list_sessions(self) -> List[CrawlSession]:
        """List all crawl sessions."""
        return list(self._sessions.values())

    def get_resources(self, session_id: str) -> List[DiscoveredResource]:
        """Retrieve discovered resources for a session."""
        return self._resources.get(session_id, [])

    def get_links(self, session_id: str) -> List[LinkObservation]:
        """Retrieve link observations for a session."""
        return self._links.get(session_id, [])

    def get_forms(self, session_id: str) -> List[FormMetadata]:
        """Retrieve form metadata for a session."""
        return self._forms.get(session_id, [])

    def get_robots(self, session_id: str) -> Optional[RobotsTxtObservation]:
        """Retrieve robots.txt observation for a session."""
        return self._robots.get(session_id)

    def get_sitemaps(self, session_id: str) -> List[SitemapObservation]:
        """Retrieve sitemap observations for a session."""
        return self._sitemaps.get(session_id, [])

    def cancel_crawl(self, session_id: str) -> bool:
        """Signal cancellation for a running crawl session."""
        if session_id in self._engines:
            self._engines[session_id].cancel()
            return True
        return False

    def compare_sessions(self, session_a_id: str, session_b_id: str) -> CrawlComparison:
        """Perform differential comparison between two crawl sessions."""
        res_a = self.get_resources(session_a_id)
        res_b = self.get_resources(session_b_id)
        forms_a = self.get_forms(session_a_id)
        forms_b = self.get_forms(session_b_id)

        session_b = self.get_session(session_b_id)
        target = session_b.target if session_b else "target"

        return CrawlHistoryEngine.compare_sessions(
            session_a_id=session_a_id,
            session_b_id=session_b_id,
            target=target,
            resources_a=res_a,
            resources_b=res_b,
            forms_a=forms_a,
            forms_b=forms_b,
        )

    def export_session(self, session_id: str, export_format: str = "json") -> str:
        """Export crawl session results to JSON, JSONL, CSV, Markdown, or HTML."""
        session = self.get_session(session_id)
        if not session:
            return ""

        resources = self.get_resources(session_id)
        forms = self.get_forms(session_id)
        links = self.get_links(session_id)
        robots = self.get_robots(session_id)
        sitemaps = self.get_sitemaps(session_id)

        fmt = export_format.lower().strip()

        if fmt == "json":
            payload = {
                "session": session.model_dump(mode="json"),
                "resources": [r.model_dump(mode="json") for r in resources],
                "forms": [f.model_dump(mode="json") for f in forms],
                "links": [l.model_dump(mode="json") for l in links],
                "robots": robots.model_dump(mode="json") if robots else None,
                "sitemaps": [s.model_dump(mode="json") for s in sitemaps],
            }
            return json.dumps(payload, indent=2)

        elif fmt == "jsonl":
            lines = [json.dumps({"type": "session", "data": session.model_dump(mode="json")})]
            for r in resources:
                lines.append(json.dumps({"type": "resource", "data": r.model_dump(mode="json")}))
            for f in forms:
                lines.append(json.dumps({"type": "form", "data": f.model_dump(mode="json")}))
            for l in links:
                lines.append(json.dumps({"type": "link", "data": l.model_dump(mode="json")}))
            return "\n".join(lines)

        elif fmt == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow([
                "resource_id", "url", "normalized_url", "status_code",
                "content_type", "category", "depth", "parent_url",
                "size_bytes", "title", "forms_count", "links_count",
            ])
            for r in resources:
                writer.writerow([
                    r.resource_id, r.url, r.normalized_url, r.status_code,
                    r.content_type, r.category.value, r.depth, r.parent_url or "",
                    r.size_bytes, r.title or "", r.forms_count, r.links_count,
                ])
            return buf.getvalue()

        elif fmt == "markdown":
            md = [
                f"# ReconX Crawl Report: {session.target}",
                f"",
                f"- **Session ID:** `{session.session_id}`",
                f"- **Status:** `{session.status}`",
                f"- **Duration:** `{session.duration_seconds}s`",
                f"- **URLs Discovered:** `{session.urls_discovered}`",
                f"- **URLs Processed:** `{session.urls_processed}`",
                f"- **Forms Discovered:** `{len(forms)}`",
                f"- **Links Recorded:** `{len(links)}`",
                f"",
                f"## Resource Categories",
                f"| Category | Count |",
                f"| :--- | :--- |",
            ]
            for cat, count in session.resources_by_category.items():
                md.append(f"| `{cat}` | {count} |")

            md.extend([
                f"",
                f"## Discovered Endpoints (Sample)",
                f"| Status | Category | URL | Depth | Title |",
                f"| :--- | :--- | :--- | :--- | :--- |",
            ])
            for r in resources[:30]:
                title_clean = (r.title or "-").replace("|", "-")[:40]
                md.append(f"| `{r.status_code}` | `{r.category.value}` | `{r.normalized_url}` | {r.depth} | {title_clean} |")

            if forms:
                md.extend([
                    f"",
                    f"## Discovered Forms (Sample)",
                    f"| Method | Action | Input Count | Hidden | Page URL |",
                    f"| :--- | :--- | :--- | :--- | :--- |",
                ])
                for f in forms[:20]:
                    md.append(f"| `{f.method}` | `{f.normalized_action}` | {len(f.inputs)} | {f.has_hidden} | `{f.associated_page_url}` |")

            return "\n".join(md)

        elif fmt == "html":
            rows = ""
            for r in resources[:50]:
                rows += f"<tr><td>{r.status_code}</td><td>{r.category.value}</td><td>{r.normalized_url}</td><td>{r.depth}</td></tr>\n"
            return f"""<!DOCTYPE html>
<html>
<head><title>ReconX Crawl: {session.target}</title><style>body{{font-family:sans-serif;padding:20px;}}table{{border-collapse:collapse;width:100%;}}th,td{{border:1px solid #ddd;padding:8px;}}</style></head>
<body>
<h1>Crawl Dossier: {session.target}</h1>
<p>Session ID: {session.session_id} | Discovered: {session.urls_discovered} | Processed: {session.urls_processed}</p>
<table><tr><th>Status</th><th>Category</th><th>URL</th><th>Depth</th></tr>
{rows}
</table></body></html>"""

        return ""


crawl_service = CrawlService()
