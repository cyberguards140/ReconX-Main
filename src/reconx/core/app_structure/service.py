"""ReconX Stage 30 — Web Application Structure Mapping Service.

Central orchestrator for application boundary resolution, page inventory aggregation,
URL hierarchy reconstruction, resource dependency mapping, client-side route integration,
API reference tracking, form metadata capture, component classification, and graph projection.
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
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from reconx.core.app_structure.boundary import ApplicationBoundaryResolver
from reconx.core.app_structure.classifier import (
    ArchitectureClassifier,
    ComponentClassifier,
)
from reconx.core.app_structure.comparison import ApplicationStructureComparator
from reconx.core.app_structure.graph import ApplicationGraphAdapter
from reconx.core.app_structure.hierarchy import UrlHierarchyBuilder
from reconx.core.app_structure.inventory import PageInventoryManager
from reconx.core.app_structure.models import (
    ApplicationApiReference,
    ApplicationArchitectureType,
    ApplicationBoundary,
    ApplicationForm,
    ApplicationPage,
    ApplicationReference,
    ApplicationResource,
    ApplicationRoute,
    ApplicationStructureComparison,
    ApplicationStructureConfig,
    ApplicationStructureSnapshot,
    ComponentCategory,
    RelationshipProvenance,
)
from reconx.core.app_structure.relationships import ResourceRelationshipExtractor
from reconx.core.utils.http_client import is_private_ip

logger = logging.getLogger("reconx.core.app_structure.service")


class ApplicationStructureService:
    """Master service for web application structure mapping and architecture intelligence."""

    PROFILES = {
        "basic_app_mapping": {
            "name": "Basic Application Mapping",
            "description": "Fast origin-level structure mapping with conservative page limits.",
            "depth": 2,
            "max_pages": 50,
            "max_resources": 100,
            "include_js_analysis": False,
            "include_routes": False,
            "include_apis": True,
            "include_forms": True,
            "include_historical": False,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout": 8.0,
        },
        "crawl_based_mapping": {
            "name": "Crawl-Based Application Mapping",
            "description": "Deep breadth-first crawl integration for complete page inventory.",
            "depth": 4,
            "max_pages": 300,
            "max_resources": 600,
            "include_js_analysis": True,
            "include_routes": False,
            "include_apis": True,
            "include_forms": True,
            "include_historical": False,
            "concurrency": 8,
            "rate_limit": 15,
            "timeout": 10.0,
        },
        "javascript_aware_mapping": {
            "name": "JavaScript-Aware Application Mapping",
            "description": "In-depth AST bundle extraction, client-side routes, and dynamic chunks.",
            "depth": 3,
            "max_pages": 150,
            "max_resources": 400,
            "include_js_analysis": True,
            "include_routes": True,
            "include_apis": True,
            "include_forms": True,
            "include_historical": False,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout": 10.0,
        },
        "api_reference_mapping": {
            "name": "API Reference Mapping",
            "description": "Targeted extraction of REST, GraphQL, and WebSocket API base paths.",
            "depth": 3,
            "max_pages": 100,
            "max_resources": 200,
            "include_js_analysis": True,
            "include_routes": False,
            "include_apis": True,
            "include_forms": False,
            "include_historical": False,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout": 8.0,
        },
        "resource_dependency_mapping": {
            "name": "Resource Dependency Mapping",
            "description": "Comprehensive mapping of static scripts, styles, fonts, and shared media.",
            "depth": 3,
            "max_pages": 150,
            "max_resources": 800,
            "include_js_analysis": True,
            "include_routes": False,
            "include_apis": False,
            "include_forms": False,
            "include_historical": False,
            "concurrency": 8,
            "rate_limit": 15,
            "timeout": 10.0,
        },
        "historical_structure_comparison": {
            "name": "Historical Structure Comparison",
            "description": "Correlation with Stage 27 web archives to identify application evolution.",
            "depth": 2,
            "max_pages": 200,
            "max_resources": 300,
            "include_js_analysis": False,
            "include_routes": True,
            "include_apis": True,
            "include_forms": False,
            "include_historical": True,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout": 10.0,
        },
        "comprehensive_app_mapping": {
            "name": "Comprehensive Application Mapping",
            "description": "Multi-vector full structure mapping combining crawl, JS, APIs, forms, and archives.",
            "depth": 4,
            "max_pages": 500,
            "max_resources": 1000,
            "include_js_analysis": True,
            "include_routes": True,
            "include_apis": True,
            "include_forms": True,
            "include_historical": True,
            "concurrency": 10,
            "rate_limit": 15,
            "timeout": 10.0,
        },
        "spa_architecture_mapping": {
            "name": "SPA Architecture Mapping",
            "description": "Optimized for modern Single Page Applications (React, Next.js, Vue, Angular).",
            "depth": 3,
            "max_pages": 100,
            "max_resources": 300,
            "include_js_analysis": True,
            "include_routes": True,
            "include_apis": True,
            "include_forms": True,
            "include_historical": False,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout": 10.0,
        },
        "multi_boundary_app_mapping": {
            "name": "Multi-Boundary Application Mapping",
            "description": "Discovers and segregates multi-origin and path-prefix application boundaries.",
            "depth": 3,
            "max_pages": 250,
            "max_resources": 500,
            "include_js_analysis": True,
            "include_routes": True,
            "include_apis": True,
            "include_forms": True,
            "include_historical": True,
            "concurrency": 6,
            "rate_limit": 12,
            "timeout": 10.0,
        },
        "stealth_app_mapping": {
            "name": "Stealth Application Mapping",
            "description": "Low-rate (2 req/s) passive structure extraction with minimal traffic impact.",
            "depth": 2,
            "max_pages": 50,
            "max_resources": 100,
            "include_js_analysis": True,
            "include_routes": True,
            "include_apis": True,
            "include_forms": True,
            "include_historical": False,
            "concurrency": 2,
            "rate_limit": 2,
            "timeout": 15.0,
        },
    }

    def __init__(self):
        self._snapshots: Dict[str, ApplicationStructureSnapshot] = {}
        self._pages_by_snapshot: Dict[str, List[ApplicationPage]] = {}
        self._resources_by_snapshot: Dict[str, List[ApplicationResource]] = {}
        self._routes_by_snapshot: Dict[str, List[ApplicationRoute]] = {}
        self._apis_by_snapshot: Dict[str, List[ApplicationApiReference]] = {}
        self._forms_by_snapshot: Dict[str, List[ApplicationForm]] = {}
        self._references_by_snapshot: Dict[str, List[ApplicationReference]] = {}
        self._comparisons: Dict[str, ApplicationStructureComparison] = {}

    def get_profiles(self) -> Dict[str, Any]:
        """Return dictionary of 10 available operational profiles."""
        return self.PROFILES

    def get_snapshot(self, snapshot_id: str) -> Optional[ApplicationStructureSnapshot]:
        """Retrieve snapshot metadata by ID."""
        return self._snapshots.get(snapshot_id)

    def list_snapshots(self) -> List[ApplicationStructureSnapshot]:
        """List all tracked application structure snapshots."""
        return list(self._snapshots.values())

    def get_pages(self, snapshot_id: str) -> List[ApplicationPage]:
        """Retrieve pages indexed in a specific snapshot."""
        return self._pages_by_snapshot.get(snapshot_id, [])

    def get_resources(self, snapshot_id: str) -> List[ApplicationResource]:
        """Retrieve static resources indexed in a specific snapshot."""
        return self._resources_by_snapshot.get(snapshot_id, [])

    def get_routes(self, snapshot_id: str) -> List[ApplicationRoute]:
        """Retrieve client-side routes indexed in a specific snapshot."""
        return self._routes_by_snapshot.get(snapshot_id, [])

    def get_apis(self, snapshot_id: str) -> List[ApplicationApiReference]:
        """Retrieve API references indexed in a specific snapshot."""
        return self._apis_by_snapshot.get(snapshot_id, [])

    def get_forms(self, snapshot_id: str) -> List[ApplicationForm]:
        """Retrieve form metadata indexed in a specific snapshot."""
        return self._forms_by_snapshot.get(snapshot_id, [])

    def get_hierarchy(self, snapshot_id: str) -> Dict[str, Any]:
        """Construct hierarchical URL summary tree for a snapshot."""
        pages = self.get_pages(snapshot_id)
        resources = self.get_resources(snapshot_id)
        tree = UrlHierarchyBuilder.build_hierarchy(pages, resources)
        return UrlHierarchyBuilder.to_summary_dict(tree)

    async def map_application_structure(
        self,
        config: ApplicationStructureConfig,
        cross_stage_pages: Optional[List[Dict[str, Any]]] = None,
        cross_stage_js: Optional[Dict[str, Any]] = None,
        cross_stage_historical: Optional[List[str]] = None,
        cross_stage_vhosts: Optional[Dict[str, str]] = None,
    ) -> ApplicationStructureSnapshot:
        """Execute complete application structure mapping workflow across multi-stage intelligence."""
        seed_target = config.target.strip()
        if not seed_target.startswith(("http://", "https://")):
            seed_target = f"https://{seed_target}"

        parsed_seed = urlparse(seed_target)
        seed_host = parsed_seed.hostname or ""

        # Validate anti-SSRF safety
        if not config.allow_private_ips and is_private_ip(seed_host):
            raise ValueError(f"Target host '{seed_host}' resolves to private/loopback IP; anti-SSRF policy rejected mapping.")

        start_time = time.monotonic()
        inventory = PageInventoryManager()
        all_references: List[ApplicationReference] = []
        all_forms: List[ApplicationForm] = []
        all_routes: List[ApplicationRoute] = []
        all_apis: List[ApplicationApiReference] = []
        collected_urls: List[str] = [seed_target]

        # 1. Ingest cross-stage pages if provided, or perform initial HTTP fetch
        detected_frameworks: List[str] = []
        generator_meta: Optional[str] = None

        if cross_stage_pages:
            for p_dict in cross_stage_pages:
                u = p_dict.get("url") or p_dict.get("original_url", "")
                if u:
                    collected_urls.append(u)
                    p_obj = inventory.add_page(
                        original_url=u,
                        status_code=p_dict.get("status_code", 200),
                        title=p_dict.get("title"),
                        canonical_url=p_dict.get("canonical_url"),
                        provenance=RelationshipProvenance.DIRECTLY_OBSERVED,
                    )
                    # Extract HTML references if html_content provided
                    if "html" in p_dict:
                        refs, forms = ResourceRelationshipExtractor.extract_from_html(u, p_dict["html"])
                        all_references.extend(refs)
                        all_forms.extend(forms)
                        p_obj.forms_count = len(forms)
                        for ref in refs:
                            if ref.relationship_type.value.startswith("page_references_"):
                                p_obj.referenced_resources.append(ref.destination_id)
        else:
            # Safe active probe of seed URL
            try:
                async with httpx.AsyncClient(
                    verify=config.verify_ssl,
                    timeout=config.timeout,
                    follow_redirects=True,
                ) as client:
                    resp = await client.get(seed_target, headers={"User-Agent": "ReconX-App-Structure/3.0.0"})
                    title = None
                    import re
                    m = re.search(r"<title[^>]*>(.*?)</title>", resp.text, re.IGNORECASE | re.DOTALL)
                    if m:
                        title = m.group(1).strip()[:150]

                    gen_m = re.search(r"""<meta[^>]+name=["']generator["'][^>]+content=["']([^"']+)["']""", resp.text, re.IGNORECASE)
                    if gen_m:
                        generator_meta = gen_m.group(1).strip()

                    page_obj = inventory.add_page(
                        original_url=seed_target,
                        status_code=resp.status_code,
                        title=title,
                        provenance=RelationshipProvenance.DIRECTLY_OBSERVED,
                    )

                    refs, forms = ResourceRelationshipExtractor.extract_from_html(seed_target, resp.text)
                    all_references.extend(refs)
                    all_forms.extend(forms)
                    page_obj.forms_count = len(forms)

                    for r in refs:
                        collected_urls.append(r.destination_id)
                        if PageInventoryManager.is_static_resource(r.destination_id):
                            inventory.add_resource(
                                url=r.destination_id,
                                referencing_page=seed_target,
                                provenance=RelationshipProvenance.DIRECTLY_OBSERVED,
                            )
                        elif r.relationship_type.value == "page_references_page":
                            inventory.add_page(
                                original_url=r.destination_id,
                                referencing_page=seed_target,
                                provenance=RelationshipProvenance.DIRECTLY_OBSERVED,
                            )
            except Exception as e:
                logger.warning(f"Seed target active probe failed: {e}")
                inventory.add_page(original_url=seed_target, status_code=0, provenance=RelationshipProvenance.INFERRED)

        # 2. Ingest JavaScript intelligence (Stage 26)
        if config.include_js_analysis and cross_stage_js:
            js_endpoints = cross_stage_js.get("endpoints", [])
            js_routes = cross_stage_js.get("routes", [])
            frameworks = cross_stage_js.get("frameworks", [])
            detected_frameworks.extend(frameworks)

            js_refs, routes_list, apis_list = ResourceRelationshipExtractor.ingest_js_intelligence(
                js_endpoints=js_endpoints,
                client_routes=js_routes,
            )
            all_references.extend(js_refs)
            all_routes.extend(routes_list)
            all_apis.extend(apis_list)

        # 3. Resolve Application Boundaries
        boundaries = ApplicationBoundaryResolver.resolve_boundaries(
            urls=collected_urls,
            seed_target=seed_target,
            vhost_associations=cross_stage_vhosts,
        )

        # 4. Associate entities with boundaries and classify components
        pages = inventory.get_pages()
        for p in pages:
            matched_b = ApplicationBoundaryResolver.find_matching_boundary(p.normalized_url, boundaries)
            if matched_b:
                p.boundary_id = matched_b.boundary_id
            p.component_category = ComponentClassifier.classify_page(p)

        resources = inventory.get_resources()
        for r in resources:
            matched_b = ApplicationBoundaryResolver.find_matching_boundary(r.normalized_url, boundaries)
            if matched_b:
                r.boundary_id = matched_b.boundary_id

        # 5. Classify Application Architecture
        arch_type, framework_name, conf = ArchitectureClassifier.classify_architecture(
            pages=pages,
            routes=all_routes,
            detected_frameworks=detected_frameworks,
            generator_meta=generator_meta,
        )

        # 6. Historical comparison if requested (Stage 27)
        hist_comparison = None
        if config.include_historical and cross_stage_historical:
            hist_comparison = ApplicationStructureComparator.compare_with_historical_urls(
                current_pages=pages,
                historical_urls=cross_stage_historical,
            )

        # 7. Project to Stage 22 Network Topology Graph
        try:
            ApplicationGraphAdapter.project_to_topology(
                target=seed_target,
                boundaries=boundaries,
                pages=pages,
                resources=resources,
                routes=all_routes,
                apis=all_apis,
                references=all_references,
            )
        except Exception as e:
            logger.warning(f"Topology graph projection warning: {e}")

        # 8. Create Snapshot Record
        duration = round(time.monotonic() - start_time, 2)
        snapshot = ApplicationStructureSnapshot(
            target=seed_target,
            boundaries=boundaries,
            pages_count=len(pages),
            routes_count=len(all_routes),
            resources_count=len(resources),
            apis_count=len(all_apis),
            forms_count=len(all_forms),
            architecture=arch_type,
            framework=framework_name,
            summary={
                "target": seed_target,
                "boundaries_count": len(boundaries),
                "pages_count": len(pages),
                "routes_count": len(all_routes),
                "resources_count": len(resources),
                "apis_count": len(all_apis),
                "forms_count": len(all_forms),
                "architecture": arch_type.value,
                "framework": framework_name,
                "duration_seconds": duration,
                "historical_analysis": hist_comparison,
            },
            captured_at=datetime.now(timezone.utc),
        )

        # Store in-memory
        self._snapshots[snapshot.snapshot_id] = snapshot
        self._pages_by_snapshot[snapshot.snapshot_id] = pages
        self._resources_by_snapshot[snapshot.snapshot_id] = resources
        self._routes_by_snapshot[snapshot.snapshot_id] = all_routes
        self._apis_by_snapshot[snapshot.snapshot_id] = all_apis
        self._forms_by_snapshot[snapshot.snapshot_id] = all_forms
        self._references_by_snapshot[snapshot.snapshot_id] = all_references

        # Compare with previous snapshot if specified
        if config.compare_with_snapshot_id and config.compare_with_snapshot_id in self._snapshots:
            base_s = self._snapshots[config.compare_with_snapshot_id]
            comp = ApplicationStructureComparator.compare_snapshots(
                base_snapshot=base_s,
                target_snapshot=snapshot,
                base_pages=self.get_pages(base_s.snapshot_id),
                target_pages=pages,
                base_resources=self.get_resources(base_s.snapshot_id),
                target_resources=resources,
                base_routes=self.get_routes(base_s.snapshot_id),
                target_routes=all_routes,
            )
            self._comparisons[comp.comparison_id] = comp
            snapshot.summary["comparison_with_base"] = comp.model_dump()

        logger.info(
            f"[{snapshot.snapshot_id}] Application mapping completed for {seed_target}: "
            f"{len(pages)} pages, {len(all_routes)} routes, {len(resources)} resources in {duration}s"
        )
        return snapshot

    # Multi-Format Serialization Helpers
    def export_json(self, snapshot_id: str) -> str:
        """Export snapshot in JSON format."""
        s = self.get_snapshot(snapshot_id)
        payload = {
            "snapshot": s.model_dump() if s else None,
            "pages": [p.model_dump() for p in self.get_pages(snapshot_id)],
            "resources": [r.model_dump() for r in self.get_resources(snapshot_id)],
            "routes": [rt.model_dump() for rt in self.get_routes(snapshot_id)],
            "apis": [a.model_dump() for a in self.get_apis(snapshot_id)],
            "forms": [f.model_dump() for f in self.get_forms(snapshot_id)],
        }
        return json.dumps(payload, indent=2, default=str)

    def export_jsonl(self, snapshot_id: str) -> str:
        """Export pages in line-delimited JSON format."""
        pages = self.get_pages(snapshot_id)
        return "\n".join(json.dumps(p.model_dump(), default=str) for p in pages)

    def export_csv(self, snapshot_id: str) -> str:
        """Export pages inventory in CSV format."""
        pages = self.get_pages(snapshot_id)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["page_id", "normalized_url", "hostname", "path", "category", "status_code", "title", "forms_count"])
        for p in pages:
            writer.writerow([p.page_id, p.normalized_url, p.hostname, p.path, p.component_category.value, p.status_code, p.title or "", p.forms_count])
        return output.getvalue()

    def export_markdown(self, snapshot_id: str) -> str:
        """Export human-readable Markdown dossier."""
        s = self.get_snapshot(snapshot_id)
        pages = self.get_pages(snapshot_id)
        routes = self.get_routes(snapshot_id)
        apis = self.get_apis(snapshot_id)
        forms = self.get_forms(snapshot_id)

        target = s.target if s else "Unknown"
        md = [
            f"# ReconX Web Application Structure Report — {target}",
            f"\n**Snapshot ID:** `{snapshot_id}`  ",
            f"**Architecture:** `{s.architecture.value if s else 'N/A'}` ({s.framework or 'generic'})  ",
            f"**Captured At:** `{s.captured_at if s else 'N/A'}`\n",
            "## Summary Metrics",
            f"- **Application Boundaries:** {len(s.boundaries) if s else 0}",
            f"- **Total Pages:** {len(pages)}",
            f"- **Client-Side Routes:** {len(routes)}",
            f"- **API References:** {len(apis)}",
            f"- **Forms (Non-Submitted):** {len(forms)}",
            "\n## Logical Application Boundaries",
            "| Name | Boundary Type | Hostnames | Path Prefixes | Confidence |",
            "|:---|:---|:---|:---|:---:|",
        ]
        if s:
            for b in s.boundaries:
                md.append(f"| `{b.name}` | `{b.boundary_type.value}` | `{', '.join(b.hostnames)}` | `{', '.join(b.path_prefixes)}` | {b.confidence:.2f} |")

        if pages:
            md.append("\n## Verified Application Pages")
            md.append("| URL | Category | Status | Title | Forms |")
            md.append("|:---|:---|:---:|:---|:---:|")
            for p in pages[:50]:
                md.append(f"| `{p.normalized_url}` | `{p.component_category.value}` | {p.status_code} | {p.title or '—'} | {p.forms_count} |")

        if routes:
            md.append("\n## Client-Side Routes (Frontend SPA)")
            md.append("| Route Pattern | Framework | Dynamic | Source Script |")
            md.append("|:---|:---|:---:|:---|")
            for rt in routes[:30]:
                md.append(f"| `{rt.route_pattern}` | {rt.framework or 'SPA'} | {'✓' if rt.is_dynamic else '✗'} | `{rt.source_resource_url.split('/')[-1] if rt.source_resource_url else '—'}` |")

        return "\n".join(md)

    def export_html(self, snapshot_id: str) -> str:
        """Export styled dark-theme HTML report."""
        md = self.export_markdown(snapshot_id)
        return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>ReconX Web Application Structure Report</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 30px; background: #0f172a; color: #f8fafc; }}
h1, h2 {{ color: #38bdf8; }}
table {{ border-collapse: collapse; width: 100%; margin: 20px 0; background: #1e293b; border-radius: 8px; overflow: hidden; }}
th, td {{ border: 1px solid #334155; padding: 10px 14px; text-align: left; }}
th {{ background: #0f172a; color: #94a3b8; font-weight: 600; }}
code {{ background: #334155; padding: 2px 6px; border-radius: 4px; color: #38bdf8; font-family: monospace; }}
</style>
</head>
<body>
<pre style="white-space: pre-wrap; font-family: inherit;">
{md}
</pre>
</body>
</html>"""


# Global singleton
application_structure_service = ApplicationStructureService()
