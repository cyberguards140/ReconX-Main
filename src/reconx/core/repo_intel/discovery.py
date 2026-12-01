"""
ReconX Stage 47 — Passive Repository, Manifest, Source Map & Build Artifact Discovery Engine.

Reuses Stage 32 (`SourceMapReferenceAuditor`, `BuildManifestDetector`), Stage 26 patterns, and
persisted Stage 7/26/32 SQLite recon evidence cleanly without destructive crawling or private probing.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.engine import Engine

from reconx.core.js_discovery.manifest import BuildManifestDetector
from reconx.core.js_discovery.sourcemap import SourceMapReferenceAuditor
from reconx.core.repo_intel.manifests import detect_manifest_format, parse_manifest_content
from reconx.core.repo_intel.models import (
    ArtifactCategory,
    BuildArtifactRecord,
    DependencyCategory,
    DependencyRecord,
    DependencyState,
    Ecosystem,
    PackageManifestRecord,
    RepoIntelConfig,
    RepoPlatform,
    RepoReferenceType,
    RepoVisibility,
    RepositoryRecord,
    RepositoryReference,
    VerificationState,
)
from reconx.core.repo_intel.normalizer import extract_repository_urls_from_text, normalize_repository_reference
from reconx.core.repo_intel.security import SafePathAndArchiveGuard, SecretSafeRedactor, sanitize_workspace_id

# Safe passive banner & comment patterns for build IDs / git commits / npm package citations inside JS bundles
_REV_RE = re.compile(r"(?i)(?:commit|revision|build_sha|git_sha|x-git-commit|version_sha)\s*[:=]\s*['\"]?([0-9a-f]{7,40})['\"]?")
_NPM_NODE_MODULES_RE = re.compile(r"node_modules/((?:@[A-Za-z0-9._-]+/)?[A-Za-z0-9._-]+)(?:@([0-9]+\.[0-9]+\.[0-9A-Za-z._-]+))?")
_WEBPACK_CHUNK_RE = re.compile(r"(?i)(?:webpackJsonp|__webpack_require__|self\.webpackChunk)")
_VITE_PRELOAD_RE = re.compile(r"(?i)(?:__vitePreload|vite/preload-helper)")
_NEXTJS_BUILD_RE = re.compile(r"(?i)(?:__NEXT_DATA__|/_next/static/)")


class PassiveRepoDiscoveryEngine:
    """Discovers repo refs, build artifacts, source maps, manifests, and bundled package citations cleanly."""

    @staticmethod
    def discover_from_inputs(
        *,
        config: RepoIntelConfig,
        workspace_id: str = "default",
        target_scope: str = "default",
        texts: Optional[List[Dict[str, Any]]] = None,
        manifests: Optional[List[Dict[str, str]]] = None,
        headers_observations: Optional[List[Dict[str, Any]]] = None,
        sourcemap_payloads: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[
        Dict[str, RepositoryRecord],
        List[RepositoryReference],
        List[PackageManifestRecord],
        List[BuildArtifactRecord],
        List[Tuple[str, str, Dict[str, Any]]],
    ]:
        """
        Return:
        - repos_by_canonical_url
        - repo_references
        - parsed_manifests
        - build_artifacts
        - raw_artifacts_for_classification: List[(artifact_type, source_location, {"text": ..., "extra": ...})]
        """
        ws = sanitize_workspace_id(workspace_id)
        custom_hosts = [h.strip().lower() for h in config.custom_git_hosts.split(",") if h.strip()]

        repos: Dict[str, RepositoryRecord] = {}
        refs: List[RepositoryReference] = []
        parsed_manifests: List[PackageManifestRecord] = []
        build_artifacts: List[BuildArtifactRecord] = []
        classify_queue: List[Tuple[str, str, Dict[str, Any]]] = []

        def _ensure_repo(norm) -> RepositoryRecord:
            if norm.canonical_url not in repos:
                repos[norm.canonical_url] = RepositoryRecord(
                    canonical_id=f"repo:{norm.platform.value}:{norm.namespace.lower()}/{norm.repo_name.lower()}",
                    workspace_id=ws,
                    target_scope=target_scope,
                    platform=norm.platform,
                    namespace=norm.namespace,
                    repo_name=norm.repo_name,
                    canonical_url=norm.canonical_url,
                    original_url=norm.original_reference,
                    visibility=RepoVisibility.PUBLIC_UNVERIFIED,
                    is_fork=norm.is_fork_candidate,
                    confidence_score=0.78,
                    verification_state=VerificationState.UNVERIFIED,
                )
            return repos[norm.canonical_url]

        # 1. Passive text / HTML / JS / docs / robots / security.txt inputs
        for item in texts or []:
            src_url = str(item.get("source_url") or "unknown://source")
            content = str(item.get("content") or "")
            disc_method = str(item.get("discovery_method") or "passive_text")
            asset_id = item.get("asset_id")
            if not content:
                continue

            # Queue ALL passive text artifacts for secret-safe redaction & exposure classification
            classify_queue.append((disc_method, src_url, {"text": content}))

            # Repo URLs in text
            if config.enable_url_discovery:
                for norm in extract_repository_urls_from_text(content, custom_git_hosts=custom_hosts):
                    if not config.enable_commit_ref_extraction and norm.reference_type == RepoReferenceType.COMMIT_REFERENCE:
                        continue
                    repo = _ensure_repo(norm)
                    if len(repos) > config.max_repositories:
                        break
                    redacted_ctx = SecretSafeRedactor.redact_text(norm.preservation_notes or src_url)[:180]
                    refs.append(RepositoryReference(
                        repo_id=repo.repo_id,
                        workspace_id=ws,
                        target_scope=target_scope,
                        reference_type=norm.reference_type,
                        platform=norm.platform,
                        original_reference=norm.original_reference,
                        normalized_reference=norm.normalized_reference,
                        branch_or_tag=norm.branch_or_tag,
                        commit_sha=norm.commit_sha,
                        subpath=norm.subpath,
                        source_url=src_url,
                        source_asset_id=asset_id,
                        extraction_context=redacted_ctx,
                        discovery_method=disc_method,
                        confidence_score=0.80,
                    ))

            # Build manifests & source maps via Stage 32 detectors
            if config.enable_build_artifact_detection:
                if disc_method == "html_page" or "<html" in content[:500].lower():
                    for mf in BuildManifestDetector.inspect_html_manifests(content, src_url) or []:
                        mt = getattr(mf.manifest_type, "value", str(mf.manifest_type))
                        cat = ArtifactCategory.NEXTJS_MANIFEST if "next" in mt.lower() else (
                            ArtifactCategory.VITE_MANIFEST if "vite" in mt.lower() else ArtifactCategory.ASSET_MANIFEST
                        )
                        build_artifacts.append(BuildArtifactRecord(
                            workspace_id=ws,
                            target_scope=target_scope,
                            artifact_category=cat,
                            build_tool=mt,
                            source_url=mf.manifest_url or src_url,
                            bundler_metadata={"source": "stage32_html_manifest"},
                            confidence_score=0.82,
                        ))
                else:
                    mf_single = BuildManifestDetector.inspect_script_manifest(src_url, content)
                    if mf_single is not None:
                        mt = getattr(mf_single.manifest_type, "value", str(mf_single.manifest_type))
                        build_artifacts.append(BuildArtifactRecord(
                            workspace_id=ws,
                            target_scope=target_scope,
                            artifact_category=ArtifactCategory.WEBPACK_MANIFEST,
                            build_tool=mt,
                            source_url=src_url,
                            bundler_metadata={"source": "stage32_script_manifest"},
                            confidence_score=0.8,
                        ))
                b_tool = "webpack" if _WEBPACK_CHUNK_RE.search(content) else (
                    "vite" if _VITE_PRELOAD_RE.search(content) else ("nextjs" if _NEXTJS_BUILD_RE.search(content) else None)
                )
                rev_m = _REV_RE.search(content)
                if b_tool or rev_m:
                    build_artifacts.append(BuildArtifactRecord(
                        workspace_id=ws,
                        target_scope=target_scope,
                        artifact_category=ArtifactCategory.BUILD_ID if rev_m else ArtifactCategory.JS_BUNDLE,
                        build_tool=b_tool or "bundler_metadata",
                        source_url=src_url,
                        revision_sha=rev_m.group(1) if rev_m else None,
                        confidence_score=0.76,
                    ))

            if config.enable_sourcemap_inspection:
                has_sm, sm_url, _sm_type = SourceMapReferenceAuditor.audit_sourcemap(src_url, script_content=content)
                if has_sm:
                    build_artifacts.append(BuildArtifactRecord(
                        workspace_id=ws,
                        target_scope=target_scope,
                        artifact_category=ArtifactCategory.SOURCE_MAP,
                        build_tool="sourcemap_reference",
                        source_url=src_url,
                        sourcemap_url=sm_url,
                        confidence_score=0.88,
                    ))
                    classify_queue.append(("source_map_ref", sm_url or src_url, {"text": f"sourceMappingURL={sm_url or ''}"}))

            # Passive bundled package hints inside JS (`node_modules/<pkg>`)
            bundled_deps: List[DependencyRecord] = []
            seen_b: set[str] = set()
            for m in _NPM_NODE_MODULES_RE.finditer(content):
                pkg_name = m.group(1)
                if pkg_name not in seen_b:
                    seen_b.add(pkg_name)
                    bundled_deps.append(DependencyRecord(
                        workspace_id=ws,
                        target_scope=target_scope,
                        ecosystem=Ecosystem.NPM,
                        package_name=pkg_name,
                        resolved_version=m.group(2),
                        dependency_state=DependencyState.BUNDLED,
                        dependency_category=DependencyCategory.RUNTIME,
                        is_direct=False,
                        registry_url=f"https://www.npmjs.com/package/{pkg_name}",
                    ))
            if bundled_deps:
                man = PackageManifestRecord(
                    workspace_id=ws,
                    target_scope=target_scope,
                    source_url=src_url,
                    manifest_format="js_bundle_node_modules",
                    package_manager="npm",
                    ecosystem=Ecosystem.NPM,
                    is_lockfile=False,
                    declared_count=len(bundled_deps),
                    dependencies=bundled_deps[: config.max_dependency_rows],
                )
                for d in man.dependencies:
                    d.manifest_id = man.manifest_id
                parsed_manifests.append(man)

        # 2. HTTP Header observations (SourceMap, X-Git-Commit, X-Powered-By, Server build tags)
        for hitem in headers_observations or []:
            src_url = str(hitem.get("source_url") or "unknown://http")
            headers = hitem.get("headers") or {}
            if config.enable_sourcemap_inspection:
                has_sm, sm_url, _sm_type = SourceMapReferenceAuditor.audit_sourcemap(src_url, headers=headers)
                if has_sm:
                    build_artifacts.append(BuildArtifactRecord(
                        workspace_id=ws,
                        target_scope=target_scope,
                        artifact_category=ArtifactCategory.SOURCE_MAP,
                        build_tool="http_header_sourcemap",
                        source_url=src_url,
                        sourcemap_url=sm_url,
                        confidence_score=0.9,
                    ))
            hdr_blob = "\n".join(f"{k}: {v}" for k, v in headers.items())
            if hdr_blob:
                classify_queue.append(("http_headers", src_url, {"text": hdr_blob}))
                for norm in extract_repository_urls_from_text(hdr_blob, custom_git_hosts=custom_hosts):
                    repo = _ensure_repo(norm)
                    refs.append(RepositoryReference(
                        repo_id=repo.repo_id,
                        workspace_id=ws,
                        target_scope=target_scope,
                        reference_type=norm.reference_type,
                        platform=norm.platform,
                        original_reference=norm.original_reference,
                        normalized_reference=norm.normalized_reference,
                        source_url=src_url,
                        discovery_method="http_headers",
                        confidence_score=0.82,
                    ))

        # 3. Direct Package Manifests & Lockfiles
        if config.enable_manifest_parsing:
            for mitem in (manifests or [])[: config.max_manifests_per_run]:
                src_url = str(mitem.get("source_url") or mitem.get("filename") or "unknown://manifest")
                fmt = mitem.get("manifest_format") or detect_manifest_format(src_url)
                raw = str(mitem.get("content") or "")
                if not fmt or not raw:
                    continue
                if not config.enable_lockfile_parsing and fmt in (
                    "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
                    "Pipfile.lock", "poetry.lock", "Cargo.lock", "go.sum",
                    "Gemfile.lock", "composer.lock",
                ):
                    continue
                parsed = parse_manifest_content(
                    source_url=src_url,
                    content=raw,
                    manifest_format=fmt,
                    workspace_id=ws,
                    target_scope=target_scope,
                    max_manifest_bytes=config.max_manifest_bytes,
                    max_dependency_rows=config.max_dependency_rows,
                )
                if parsed:
                    if parsed.repo_url_extracted:
                        norm = normalize_repository_reference(parsed.repo_url_extracted, custom_git_hosts=custom_hosts)
                        if norm:
                            repo = _ensure_repo(norm)
                            parsed.repo_id = repo.repo_id
                            if parsed.license_spdx and not repo.license_spdx:
                                repo.license_spdx = parsed.license_spdx
                            refs.append(RepositoryReference(
                                repo_id=repo.repo_id,
                                workspace_id=ws,
                                target_scope=target_scope,
                                reference_type=RepoReferenceType.PACKAGE_MANIFEST,
                                platform=norm.platform,
                                original_reference=parsed.repo_url_extracted,
                                normalized_reference=norm.normalized_reference,
                                source_url=src_url,
                                discovery_method=f"manifest:{fmt}",
                                confidence_score=0.88,
                            ))
                    parsed_manifests.append(parsed)
                    classify_queue.append(("package_manifest", src_url, {"text": raw}))

        # 4. Already-retrieved Source Map JSON payloads (safe size + path traversal checked)
        for sm_item in sourcemap_payloads or []:
            sm_url = str(sm_item.get("source_url") or "unknown://sourcemap.map")
            raw_sm = str(sm_item.get("content") or "")
            if not raw_sm:
                continue
            SafePathAndArchiveGuard.check_payload_size(raw_sm, config.max_sourcemap_bytes, label="SourceMap JSON")
            try:
                sm_json = json.loads(raw_sm)
                sources = sm_json.get("sources") if isinstance(sm_json, dict) else []
                safe_sources: List[str] = []
                rejected_paths: List[str] = []
                for sp in (sources or [])[:500]:
                    sp_str = str(sp).removeprefix("webpack:///").removeprefix("webpack://")
                    try:
                        safe_sources.append(SafePathAndArchiveGuard.validate_relative_path(sp_str))
                    except Exception:
                        rejected_paths.append(sp_str[:120])
                build_artifacts.append(BuildArtifactRecord(
                    workspace_id=ws,
                    target_scope=target_scope,
                    artifact_category=ArtifactCategory.SOURCE_MAP,
                    build_tool="sourcemap_json",
                    source_url=sm_url,
                    sourcemap_url=sm_url,
                    sourcemap_fetched=True,
                    bundler_metadata={"sources_count": len(safe_sources), "sample_sources": safe_sources[:20], "rejected_paths_count": len(rejected_paths)},
                    confidence_score=0.92,
                ))
                classify_queue.append(("source_map_json", sm_url, {"text": raw_sm[:200000]}))
            except Exception:
                pass

        return repos, refs, parsed_manifests, build_artifacts, classify_queue

    @staticmethod
    def load_passive_db_texts(engine: Engine, workspace_id: str = "default", limit: int = 200) -> List[Dict[str, Any]]:
        """Read already-collected ReconX SQLite reconnaissance data safely (zero live target requests)."""
        texts: List[Dict[str, Any]] = []
        with engine.connect() as conn:
            tbls = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}
            for tbl, col_url, col_txt, method in (
                ("app_js_assets", "url", "raw_snippet", "js_bundle"),
                ("app_js_urls", "js_url", "source_url", "js_url_ref"),
                ("web_http_responses", "url", "body_preview", "html_page"),
                ("api_endpoints", "url", "description", "api_endpoint"),
                ("web_endpoints", "normalized_url", "normalized_url", "web_endpoint"),
                ("app_comm_assets", "normalized_url", "sourcemap_url", "js_bundle"),
                ("js_inventory_assets", "url", "source_map_url", "js_bundle"),
                ("js_manifests", "manifest_url", "routes_map_json", "build_manifest"),
            ):
                if tbl not in tbls:
                    continue
                cols = {r[1] for r in conn.execute(text(f"PRAGMA table_info({tbl})")).fetchall()}
                sel_u = col_url if col_url in cols else ("url" if "url" in cols else "id")
                sel_t = col_txt if col_txt in cols else None
                if sel_t:
                    rows = conn.execute(text(f"SELECT {sel_u}, {sel_t} FROM {tbl} LIMIT :lim"), {"lim": limit}).fetchall()
                    for r in rows:
                        u_str = str(r[0] or f"db://{tbl}")
                        val = str(r[1] or "")
                        if tbl in ("app_comm_assets", "js_inventory_assets") and val:
                            val = f"//# sourceMappingURL={val}"
                        elif tbl == "web_endpoints":
                            val = u_str
                        if val:
                            texts.append({"source_url": u_str, "content": val, "discovery_method": method})
        return texts
