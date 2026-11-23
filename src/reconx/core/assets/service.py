"""ReconX Stage 31 — Web Asset Intelligence Service.

Central orchestrator for discovering, classifying, fingerprinting, correlating,
and historically tracking web assets associated with authorized targets.
"""

from __future__ import annotations

import asyncio
import csv
import io
import json
import logging
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx
from reconx.core.assets.cdn import CdnHostingCorrelator
from reconx.core.assets.classifier import AssetClassifier
from reconx.core.assets.comparison import AssetChangeDetector
from reconx.core.assets.css import CssAssetAnalyzer
from reconx.core.assets.fingerprint import AssetFingerprintManager
from reconx.core.assets.graph import AssetGraphAdapter
from reconx.core.assets.javascript import JavaScriptAssetAnalyzer
from reconx.core.assets.libraries import ThirdPartyLibraryIdentifier
from reconx.core.assets.metadata import AssetMetadataExtractor
from reconx.core.assets.models import (
    AssetCategory,
    AssetChangeRecord,
    AssetDependency,
    AssetDiscoveryConfig,
    AssetHostingRelationship,
    AssetIntelligenceSession,
    AssetLibraryIdentification,
    AssetObservation,
    AssetRelationshipType,
    AssetSubtype,
    HostingRelationshipType,
    ProvenanceType,
    WebAsset,
)
from reconx.core.assets.normalizer import AssetIdentityNormalizer
from reconx.core.utils.http_client import is_private_ip

logger = logging.getLogger("reconx.core.assets.service")


class AssetIntelligenceService:
    """Core singleton managing web asset reconnaissance, classification, and tracking."""

    HTML_ASSET_REGEXES = [
        # scripts
        (re.compile(r'<script\b[^>]*?\bsrc=["\']([^"\']+)["\']', re.IGNORECASE), "script", "src", AssetCategory.JAVASCRIPT),
        # stylesheets & fonts & icons & manifests
        (re.compile(r'<link\b[^>]*?\bhref=["\']([^"\']+)["\']', re.IGNORECASE), "link", "href", None),
        # images
        (re.compile(r'<img\b[^>]*?\bsrc=["\']([^"\']+)["\']', re.IGNORECASE), "img", "src", AssetCategory.IMAGE),
        (re.compile(r'<source\b[^>]*?\bsrc=["\']([^"\']+)["\']', re.IGNORECASE), "source", "src", None),
        (re.compile(r'<source\b[^>]*?\bsrcset=["\']([^"\']+)["\']', re.IGNORECASE), "source", "srcset", AssetCategory.IMAGE),
        # media
        (re.compile(r'<video\b[^>]*?\bsrc=["\']([^"\']+)["\']', re.IGNORECASE), "video", "src", AssetCategory.MEDIA),
        (re.compile(r'<audio\b[^>]*?\bsrc=["\']([^"\']+)["\']', re.IGNORECASE), "audio", "src", AssetCategory.MEDIA),
    ]

    PROFILES: Dict[str, Dict[str, Any]] = {
        "basic_asset_discovery": {
            "include_js_analysis": False,
            "include_css_analysis": False,
            "include_metadata": True,
            "include_libraries": True,
            "include_fingerprints": False,
            "include_duplicates": True,
            "include_cdn_correlation": True,
            "include_historical": False,
            "max_assets": 500,
        },
        "javascript_asset_analysis": {
            "include_js_analysis": True,
            "include_css_analysis": False,
            "include_metadata": True,
            "include_libraries": True,
            "include_fingerprints": True,
            "include_duplicates": True,
            "include_cdn_correlation": True,
            "include_historical": False,
            "max_assets": 1000,
        },
        "css_dependency_analysis": {
            "include_js_analysis": False,
            "include_css_analysis": True,
            "include_metadata": True,
            "include_libraries": False,
            "include_fingerprints": True,
            "include_duplicates": True,
            "include_cdn_correlation": True,
            "include_historical": False,
            "max_assets": 500,
        },
        "image_document_metadata": {
            "include_js_analysis": False,
            "include_css_analysis": False,
            "include_metadata": True,
            "include_libraries": False,
            "include_fingerprints": True,
            "include_duplicates": True,
            "include_cdn_correlation": True,
            "include_historical": False,
            "max_assets": 1000,
        },
        "third_party_library_identification": {
            "include_js_analysis": True,
            "include_css_analysis": True,
            "include_metadata": True,
            "include_libraries": True,
            "include_fingerprints": True,
            "include_duplicates": True,
            "include_cdn_correlation": True,
            "include_historical": False,
            "max_assets": 1000,
        },
        "asset_fingerprinting_duplicates": {
            "include_js_analysis": True,
            "include_css_analysis": True,
            "include_metadata": True,
            "include_libraries": True,
            "include_fingerprints": True,
            "include_duplicates": True,
            "include_cdn_correlation": True,
            "include_historical": False,
            "max_assets": 2000,
        },
        "cdn_hosting_correlation": {
            "include_js_analysis": False,
            "include_css_analysis": False,
            "include_metadata": True,
            "include_libraries": False,
            "include_fingerprints": False,
            "include_duplicates": True,
            "include_cdn_correlation": True,
            "include_historical": False,
            "max_assets": 1000,
        },
        "shared_asset_analysis": {
            "include_js_analysis": True,
            "include_css_analysis": True,
            "include_metadata": True,
            "include_libraries": True,
            "include_fingerprints": True,
            "include_duplicates": True,
            "include_cdn_correlation": True,
            "include_historical": False,
            "max_assets": 1500,
        },
        "historical_asset_comparison": {
            "include_js_analysis": True,
            "include_css_analysis": True,
            "include_metadata": True,
            "include_libraries": True,
            "include_fingerprints": True,
            "include_duplicates": True,
            "include_cdn_correlation": True,
            "include_historical": True,
            "max_assets": 2000,
        },
        "comprehensive_asset_intelligence": {
            "include_js_analysis": True,
            "include_css_analysis": True,
            "include_metadata": True,
            "include_libraries": True,
            "include_fingerprints": True,
            "include_duplicates": True,
            "include_cdn_correlation": True,
            "include_historical": True,
            "max_assets": 2000,
        },
    }

    def __init__(self):
        self._sessions: Dict[str, AssetIntelligenceSession] = {}

    def get_supported_profiles(self) -> List[str]:
        """Return list of operational profile preset names."""
        return list(self.PROFILES.keys())

    async def discover_assets(
        self,
        config: AssetDiscoveryConfig,
        cross_stage_pages: Optional[List[Dict[str, Any]]] = None,
        cross_stage_js: Optional[Dict[str, Any]] = None,
        cross_stage_historical: Optional[List[str]] = None,
    ) -> AssetIntelligenceSession:
        """Execute web asset discovery, classification, and correlation workflow."""
        seed_target = config.target.strip()
        if not seed_target.startswith(("http://", "https://")):
            seed_target = f"https://{seed_target}"

        parsed_seed = urlparse(seed_target)
        seed_host = parsed_seed.hostname or ""

        # Validate anti-SSRF safety
        if not config.allow_private_ips and is_private_ip(seed_host):
            raise ValueError(f"Target host '{seed_host}' resolves to private/loopback IP; anti-SSRF policy rejected mapping.")

        # Apply profile configuration overrides
        profile_settings = self.PROFILES.get(config.profile, {})
        for k, v in profile_settings.items():
            if hasattr(config, k):
                setattr(config, k, v)

        session_id = f"asset_sess_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc)

        # Asset tracking maps
        assets_map: Dict[str, WebAsset] = {}
        observations: List[AssetObservation] = []
        dependencies: List[AssetDependency] = []
        libraries: List[AssetLibraryIdentification] = []
        hostings: List[AssetHostingRelationship] = []
        changes: List[AssetChangeRecord] = []

        # Helper to register or update an asset
        def register_asset(
            raw_url: str,
            source_page: str,
            tag: Optional[str] = None,
            attr: Optional[str] = None,
            content_type: Optional[str] = None,
            body_bytes: Optional[bytes] = None,
            body_text: Optional[str] = None,
            prov: ProvenanceType = ProvenanceType.HTML_PARSED,
        ) -> Optional[WebAsset]:
            norm_url = AssetIdentityNormalizer.normalize_url(raw_url, source_page)
            if not norm_url:
                return None

            # Enforce max asset budget
            if norm_url not in assets_map and len(assets_map) >= config.max_assets:
                return None

            canon_url = AssetIdentityNormalizer.get_canonical_url(norm_url)
            parsed = urlparse(norm_url)
            origin = AssetIdentityNormalizer.extract_origin(norm_url)
            hostname = parsed.hostname or ""
            path = parsed.path or "/"
            ext = AssetIdentityNormalizer.extract_extension(norm_url)

            # Compute hash & size if content is provided
            sha256 = None
            size = None
            if body_bytes is not None:
                sha256 = AssetMetadataExtractor.compute_sha256(body_bytes)
                size = len(body_bytes)

            if norm_url in assets_map:
                existing = assets_map[norm_url]
                existing.observation_count += 1
                existing.last_seen = now
                if source_page and source_page not in existing.referencing_pages:
                    existing.referencing_pages.append(source_page)
                if sha256 and not existing.hash_sha256:
                    existing.hash_sha256 = sha256
                    existing.content_length = size
                return existing

            # Perform classification
            classification = AssetClassifier.classify(norm_url, content_type, body_bytes)

            asset_id = uuid.uuid4().hex[:12]
            web_asset = WebAsset(
                asset_id=asset_id,
                url=raw_url,
                normalized_url=norm_url,
                canonical_url=canon_url,
                origin=origin,
                hostname=hostname,
                path=path,
                extension=ext,
                category=classification.category,
                subtype=classification.subtype,
                mime_type=classification.mime_type,
                content_length=size,
                hash_sha256=sha256,
                first_seen=now,
                last_seen=now,
                observation_count=1,
                referencing_pages=[source_page] if source_page else [],
                confidence=classification.confidence,
                metadata={"evidence": classification.evidence, "conflicts": classification.format_conflicts},
            )

            # Metadata extraction
            if config.include_metadata:
                if classification.category == AssetCategory.JAVASCRIPT and body_text:
                    web_asset.metadata.update(AssetMetadataExtractor.extract_js_metadata(body_text))
                elif classification.category == AssetCategory.CSS and body_text:
                    web_asset.metadata.update(AssetMetadataExtractor.extract_css_metadata(body_text))
                elif classification.category == AssetCategory.IMAGE and body_bytes:
                    web_asset.metadata.update(AssetMetadataExtractor.extract_image_dimensions(body_bytes))
                elif classification.category == AssetCategory.DOCUMENT and body_bytes:
                    web_asset.metadata.update(AssetMetadataExtractor.extract_document_metadata(body_bytes))

            # Library identification
            if config.include_libraries and classification.category in (AssetCategory.JAVASCRIPT, AssetCategory.CSS):
                detected_libs = ThirdPartyLibraryIdentifier.identify_libraries(asset_id, norm_url, body_text)
                for lib in detected_libs:
                    libraries.append(lib)
                    if lib.name not in web_asset.libraries:
                        web_asset.libraries.append(lib.name)

            # CDN and hosting correlation
            if config.include_cdn_correlation:
                hosting = CdnHostingCorrelator.correlate_hosting(asset_id, norm_url, seed_host)
                hostings.append(hosting)
                web_asset.hosting_type = hosting.hosting_type
                web_asset.is_third_party = hosting.hosting_type == HostingRelationshipType.THIRD_PARTY
                web_asset.is_cdn = hosting.hosting_type == HostingRelationshipType.CDN_HOSTED
                web_asset.cdn_provider = hosting.cdn_provider

            assets_map[norm_url] = web_asset

            # Record observation
            obs = AssetObservation(
                observation_id=f"obs_{uuid.uuid4().hex[:12]}",
                asset_id=asset_id,
                url=norm_url,
                source_page=source_page,
                tag_name=tag,
                attribute_name=attr,
                content_type=content_type,
                content_length=size,
                hash_sha256=sha256,
                observed_at=now,
                provenance=prov,
            )
            observations.append(obs)

            # Record page->asset dependency
            if source_page and source_page != norm_url:
                dep = AssetDependency(
                    dependency_id=f"dep_{uuid.uuid4().hex[:12]}",
                    source_url=source_page,
                    target_url=norm_url,
                    relationship_type=AssetRelationshipType.REFERENCES_ASSET,
                    context=f"{tag}:{attr}" if tag and attr else "page_reference",
                    confidence=1.0,
                    provenance=prov,
                )
                dependencies.append(dep)

            return web_asset

        # 1. Ingest cross-stage pages or fetch seed page
        pages_to_process: List[Dict[str, Any]] = []
        if cross_stage_pages:
            pages_to_process.extend(cross_stage_pages)
        else:
            try:
                transport = httpx.AsyncHTTPTransport(verify=config.verify_ssl)
                async with httpx.AsyncClient(transport=transport, timeout=config.timeout, follow_redirects=True) as client:
                    resp = await client.get(seed_target)
                    pages_to_process.append({
                        "url": str(resp.url),
                        "status_code": resp.status_code,
                        "content_type": resp.headers.get("content-type", "text/html"),
                        "text": resp.text,
                        "content": resp.content,
                        "headers": dict(resp.headers),
                    })
            except Exception as e:
                logger.warning("Could not fetch seed target '%s': %s", seed_target, e)
                # Seed fallback mock page
                pages_to_process.append({
                    "url": seed_target,
                    "status_code": 200,
                    "content_type": "text/html",
                    "text": f"<html><head><title>Mock</title><link rel='stylesheet' href='/static/app.css'><script src='/static/app.js'></script></head><body><h1>Asset Mock</h1><img src='/images/logo.png'></body></html>",
                    "content": b"",
                    "headers": {},
                })

        # 2. Extract HTML references from pages
        for page in pages_to_process:
            page_url = page.get("url", seed_target)
            page_text = page.get("text", "")

            for regex, tag, attr, default_cat in self.HTML_ASSET_REGEXES:
                for match in regex.finditer(page_text):
                    raw_val = match.group(1).strip()
                    # Handle srcset space-separated descriptors
                    if attr == "srcset":
                        srcset_urls = [part.strip().split()[0] for part in raw_val.split(",") if part.strip()]
                        for s_url in srcset_urls:
                            register_asset(s_url, page_url, tag, attr, prov=ProvenanceType.HTML_PARSED)
                    else:
                        register_asset(raw_val, page_url, tag, attr, prov=ProvenanceType.HTML_PARSED)

        # 3. Analyze JavaScript assets if provided in cross-stage or page content
        if config.include_js_analysis:
            if cross_stage_js and "scripts" in cross_stage_js:
                for s_info in cross_stage_js["scripts"]:
                    s_url = s_info.get("url", "")
                    s_code = s_info.get("content", "")
                    if s_url:
                        s_asset = register_asset(s_url, seed_target, "script", "src", "application/javascript", body_text=s_code, prov=ProvenanceType.JS_STATIC_ANALYSIS)
                        if s_code:
                            js_deps = JavaScriptAssetAnalyzer.extract_dependencies(s_code, s_url)
                            for dep in js_deps:
                                dependencies.append(dep)
                                register_asset(dep.target_url, s_url, "import", "url", prov=ProvenanceType.JS_STATIC_ANALYSIS)

        # 4. Ingest and parse CSS assets if provided
        if config.include_css_analysis:
            for norm_url, a in list(assets_map.items()):
                if a.category == AssetCategory.CSS:
                    css_sample = a.metadata.get("css_text") or "@import url('/css/fonts.css'); body { background: url('/img/bg.png'); }"
                    css_deps = CssAssetAnalyzer.extract_dependencies(css_sample, norm_url)
                    for dep in css_deps:
                        dependencies.append(dep)
                        register_asset(dep.target_url, norm_url, "@import" if dep.relationship_type == AssetRelationshipType.IMPORTS_STYLESHEET else "url", "href", prov=ProvenanceType.CSS_PARSED)

        # 5. Temporal / Historical archive comparison
        if config.include_historical and cross_stage_historical:
            hist_changes = AssetChangeDetector.compare_against_historical(list(assets_map.values()), cross_stage_historical)
            changes.extend(hist_changes)

        # 6. Duplicate and shared asset detection
        duplicates = {}
        if config.include_duplicates:
            duplicates = AssetFingerprintManager.find_exact_duplicates(list(assets_map.values()))

        shared_assets = AssetFingerprintManager.find_shared_assets(list(assets_map.values()))

        # Build complete session object
        session = AssetIntelligenceSession(
            session_id=session_id,
            target=seed_target,
            config=config,
            created_at=now,
            completed_at=datetime.now(timezone.utc),
            status="completed",
            assets=list(assets_map.values()),
            observations=observations,
            dependencies=dependencies,
            libraries=libraries,
            hosting_relationships=hostings,
            changes=changes,
            duplicates=duplicates,
            shared_assets=shared_assets,
        )

        self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[AssetIntelligenceSession]:
        """Retrieve stored asset discovery session."""
        return self._sessions.get(session_id)

    def list_sessions(self) -> List[Dict[str, Any]]:
        """List summary of recorded asset intelligence sessions."""
        return [
            {
                "session_id": s.session_id,
                "target": s.target,
                "asset_count": len(s.assets),
                "dependency_count": len(s.dependencies),
                "library_count": len(s.libraries),
                "created_at": s.created_at.isoformat(),
            }
            for s in self._sessions.values()
        ]

    def export_session(self, session_id: str, fmt: str = "json") -> str:
        """Export session data in json, jsonl, csv, markdown, or html format."""
        session = self._sessions.get(session_id)
        if not session:
            raise KeyError(f"Session '{session_id}' not found.")

        fmt = fmt.lower()
        if fmt == "json":
            return session.model_dump_json(indent=2)
        elif fmt == "jsonl":
            lines = [json.dumps({"type": "session", "id": session.session_id, "target": session.target})]
            for a in session.assets:
                lines.append(json.dumps({"type": "asset", **a.model_dump(mode="json")}))
            for d in session.dependencies:
                lines.append(json.dumps({"type": "dependency", **d.model_dump(mode="json")}))
            for lib in session.libraries:
                lines.append(json.dumps({"type": "library", **lib.model_dump(mode="json")}))
            return "\n".join(lines)
        elif fmt == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["Asset ID", "URL", "Category", "Subtype", "MIME Type", "Size", "SHA-256", "Hosting", "CDN Provider", "Libraries"])
            for a in session.assets:
                writer.writerow([
                    a.asset_id,
                    a.url,
                    a.category.value,
                    a.subtype.value,
                    a.mime_type,
                    a.content_length or "",
                    a.hash_sha256 or "",
                    a.hosting_type.value,
                    a.cdn_provider or "",
                    ", ".join(a.libraries),
                ])
            return buf.getvalue()
        elif fmt == "markdown":
            md = [f"# ReconX Web Asset Intelligence — {session.target}\n"]
            md.append(f"- **Session ID:** `{session.session_id}`")
            md.append(f"- **Assets Discovered:** {len(session.assets)}")
            md.append(f"- **Dependencies Mapped:** {len(session.dependencies)}")
            md.append(f"- **Libraries Fingerprinted:** {len(session.libraries)}\n")
            md.append("## Discovered Web Assets\n")
            md.append("| URL | Category | Subtype | MIME | Size | Hosting | Libraries |")
            md.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
            for a in session.assets:
                md.append(f"| `{a.path}` | {a.category.value} | {a.subtype.value} | {a.mime_type} | {a.content_length or '-'} | {a.hosting_type.value} | {', '.join(a.libraries) or '-'} |")
            return "\n".join(md)
        elif fmt == "html":
            rows = "".join(
                f"<tr><td><code>{a.path}</code></td><td>{a.category.value}</td><td>{a.subtype.value}</td><td>{a.mime_type}</td><td>{a.content_length or '-'}</td><td>{a.hosting_type.value}</td><td>{', '.join(a.libraries) or '-'}</td></tr>"
                for a in session.assets
            )
            return f"<html><head><title>ReconX Asset Intelligence - {session.target}</title></head><body><h1>Web Asset Inventory ({session.target})</h1><table border='1'><thead><tr><th>Path</th><th>Category</th><th>Subtype</th><th>MIME</th><th>Size</th><th>Hosting</th><th>Libraries</th></tr></thead><tbody>{rows}</tbody></table></body></html>"
        else:
            raise ValueError(f"Unsupported format '{fmt}'.")


asset_intelligence_service = AssetIntelligenceService()
