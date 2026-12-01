"""
ReconX Stage 35 — Passive-First Discovery & Safe SSRF-Hardened Retrieval Engine.

Passive by default: collects schema URL pointers & frontend references from existing
Stage 34/33/25/30/27 caches without touching the network unless `enable_retrieval=True`
is explicitly activated for authorized targets.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlsplit

import httpx

from reconx.core.api_intelligence.models import ApiEndpoint, ApiEndpointCategory
from reconx.core.api_intelligence.service import api_intel_service
from reconx.core.api_schema.catalogue import STAGE35_CANDIDATE_PATHS
from reconx.core.api_schema.models import (
    ApiSchemaConfig,
    RetrievalStatus,
    SourceKind,
    SourceRecord,
)
from reconx.core.api_schema.parsers import normalize_api_path
from reconx.core.api_schema.security import validate_retrieval_url
from reconx.core.app_structure.models import ComponentCategory
from reconx.core.app_structure.service import application_structure_service
from reconx.core.archive.models import HistoricalResourceCategory
from reconx.core.archive.service import archive_service
from reconx.core.crawler.service import crawl_service
from reconx.core.js_endpoints.models import EndpointCategory
from reconx.core.js_endpoints.service import js_endpoint_service


_DOC_PATH_KEYWORDS = (
    "openapi",
    "swagger",
    "api-docs",
    "apidocs",
    "schema.json",
    "schema.yaml",
    "schema.yml",
)

_ALLOWED_SPEC_CONTENT_TYPES = (
    "application/json",
    "application/openapi",
    "application/vnd.oai.openapi",
    "application/yaml",
    "application/x-yaml",
    "text/yaml",
    "text/x-yaml",
    "text/plain",
)


def _looks_like_schema_url(url_or_path: str) -> bool:
    low = (url_or_path or "").lower().split("?")[0]
    return any(kw in low for kw in _DOC_PATH_KEYWORDS)


def _target_origin(target: str) -> str:
    t = (target or "").strip()
    if not t:
        return ""
    if "://" in t:
        p = urlsplit(t)
        return f"{p.scheme}://{p.netloc}"
    return f"https://{t}"


def gather_cross_stage_intelligence(
    target: str,
    *,
    stage34_session_id: Optional[str] = None,
) -> Tuple[List[SourceRecord], List[ApiEndpoint], Dict[str, List[str]]]:
    """
    Passively aggregate schema URL candidates, observed API endpoints (Stage 34),
    and frontend asset associations (Stages 33/25/30/27) without making HTTP requests.
    """
    sources: List[SourceRecord] = []
    seen_urls: set[str] = set()
    endpoints: List[ApiEndpoint] = []
    seen_ep_ids: set[str] = set()
    frontend_links_by_path: Dict[str, List[str]] = {}
    t_host = (urlsplit(_target_origin(target)).hostname or "").lower()

    def _matches_target(value: str) -> bool:
        if not t_host or t_host in ("local", "inline"):
            return True
        if value.startswith("/"):
            return True
        h = (urlsplit(value).hostname or "").lower() if "://" in value else value.lower()
        return h == t_host or h.endswith(f".{t_host}")

    def _add_source(stype: SourceKind, ref: str) -> None:
        if not ref or ref in seen_urls:
            return
        seen_urls.add(ref)
        sources.append(
            SourceRecord(
                source_type=stype,
                source_ref=ref,
                status=RetrievalStatus.DISCOVERED,
            )
        )

    def _add_asset_link(ep_path: str, asset_url: Optional[str]) -> None:
        if not ep_path or not asset_url:
            return
        norm_p = normalize_api_path(ep_path)
        frontend_links_by_path.setdefault(norm_p, [])
        if asset_url not in frontend_links_by_path[norm_p]:
            frontend_links_by_path[norm_p].append(asset_url)

    # 1. Stage 34 API Endpoints
    s34_sessions = []
    if stage34_session_id:
        s = api_intel_service.get_session(stage34_session_id)
        if s:
            s34_sessions = [s]
    else:
        for s_meta in api_intel_service.list_sessions():
            s = api_intel_service.get_session(s_meta["session_id"])
            if s and (_matches_target(s.target) or s.target == target):
                s34_sessions.append(s)

    for s in s34_sessions:
        for ep in s.endpoints:
            if ep.endpoint_id not in seen_ep_ids:
                seen_ep_ids.add(ep.endpoint_id)
                endpoints.append(ep)
            if ep.category == ApiEndpointCategory.DOCS_SPEC or _looks_like_schema_url(ep.canonical_url):
                _add_source(SourceKind.STAGE34, ep.canonical_url)

    # 2. Stage 33 JS Endpoint Extraction
    for js_sess in list(js_endpoint_service._sessions.values()):
        if not _matches_target(js_sess.target):
            continue
        for jep in js_sess.endpoints:
            if jep.category == EndpointCategory.DOCUMENTATION_SCHEMA or _looks_like_schema_url(jep.normalized_endpoint):
                candidate = jep.normalized_endpoint if "://" in jep.normalized_endpoint else urljoin(_target_origin(js_sess.target), jep.normalized_endpoint)
                _add_source(SourceKind.STAGE33, candidate)
            if jep.source_script_url:
                _add_asset_link(jep.base_path or jep.normalized_endpoint, jep.source_script_url)
            if jep.referring_page:
                _add_asset_link(jep.base_path or jep.normalized_endpoint, jep.referring_page)

    # 3. Stage 25 Crawler resources
    for csess_id, csess in list(crawl_service._sessions.items()):
        if not _matches_target(csess.target):
            continue
        for res in crawl_service._resources.get(csess_id, []):
            url_str = str(getattr(res, "normalized_url", "") or getattr(res, "url", ""))
            if _looks_like_schema_url(url_str):
                _add_source(SourceKind.STAGE25, url_str)

    # 4. Stage 30 Application Structure pages & API refs
    for snap_id, snap in list(application_structure_service._snapshots.items()):
        if not _matches_target(snap.target):
            continue
        for page in application_structure_service._pages_by_snapshot.get(snap_id, []):
            if getattr(page, "component_category", None) == ComponentCategory.DOCUMENTATION or _looks_like_schema_url(page.path):
                _add_source(SourceKind.STAGE30, page.normalized_url)
        for aref in application_structure_service._apis_by_snapshot.get(snap_id, []):
            _add_asset_link(aref.endpoint_pattern, aref.source_url)
            if _looks_like_schema_url(aref.endpoint_pattern):
                _add_source(SourceKind.STAGE30, urljoin(_target_origin(snap.target), aref.endpoint_pattern))

    # 5. Stage 27 Archive historical URLs
    for asess_id, asess in list(archive_service._sessions.items()):
        if not _matches_target(asess.target):
            continue
        for hsum in archive_service._summaries.get(asess_id, []):
            if getattr(hsum, "category", None) == HistoricalResourceCategory.DOCUMENTATION or _looks_like_schema_url(hsum.normalized_url):
                _add_source(SourceKind.STAGE27, hsum.normalized_url)

    return sources, endpoints, frontend_links_by_path


class SafeSpecRetriever:
    """Controlled GET/HEAD-only HTTP specification fetcher with per-hop SSRF validation."""

    USER_AGENT = "ReconX-SchemaIntel/3.5.0"

    async def fetch_url(
        self,
        url: str,
        config: ApiSchemaConfig,
        *,
        is_cancelled: Optional[Callable[[], bool]] = None,
    ) -> Tuple[SourceRecord, Optional[str]]:
        """
        Safely retrieve an authorized specification URL with strict:
          - HTTP/HTTPS GET/HEAD only
          - pre-request + every-hop SSRF/DNS-rebinding check
          - streaming max size bound
          - content-type validation (refusing HTML documentation UI pages as parsed specs)
        """
        if is_cancelled and is_cancelled():
            return (
                SourceRecord(
                    source_type=SourceKind.URL,
                    source_ref=url,
                    status=RetrievalStatus.CANCELLED,
                    error_message="Retrieval cancelled prior to execution.",
                ),
                None,
            )

        if not config.enable_retrieval:
            return (
                SourceRecord(
                    source_type=SourceKind.URL,
                    source_ref=url,
                    status=RetrievalStatus.SKIPPED_PASSIVE,
                    error_message="Passive mode: enable_retrieval is OFF.",
                ),
                None,
            )

        current_url = url
        hops = 0
        max_hops = config.max_redirects if config.follow_redirects else 0

        async with httpx.AsyncClient(
            timeout=config.request_timeout_seconds,
            follow_redirects=False,
            verify=True,
            headers={"User-Agent": self.USER_AGENT, "Accept": "application/json, application/yaml, text/yaml, */*;q=0.5"},
        ) as client:
            while True:
                if is_cancelled and is_cancelled():
                    return (
                        SourceRecord(
                            source_type=SourceKind.URL,
                            source_ref=current_url,
                            status=RetrievalStatus.CANCELLED,
                            error_message="Retrieval cancelled.",
                        ),
                        None,
                    )

                ok, msg_or_norm, _, _ = validate_retrieval_url(
                    current_url,
                    allow_private_network=bool(config.allow_private_network),
                    allowed_domains=config.allowed_domains or None,
                    authorized_lab_cidrs=config.authorized_lab_cidrs or None,
                )
                if not ok:
                    return (
                        SourceRecord(
                            source_type=SourceKind.URL,
                            source_ref=current_url,
                            status=RetrievalStatus.BLOCKED_REDIRECT if hops > 0 else RetrievalStatus.BLOCKED_SSRF,
                            error_message=msg_or_norm,
                        ),
                        None,
                    )
                current_url = msg_or_norm

                try:
                    async with client.stream("GET", current_url) as resp:
                        if resp.status_code in (301, 302, 303, 307, 308):
                            loc = resp.headers.get("location")
                            if not loc or not config.follow_redirects:
                                return (
                                    SourceRecord(
                                        source_type=SourceKind.URL,
                                        source_ref=current_url,
                                        status=RetrievalStatus.BLOCKED_REDIRECT,
                                        http_status=resp.status_code,
                                        error_message="HTTP redirect blocked (follow_redirects is disabled).",
                                    ),
                                    None,
                                )
                            if hops >= max_hops:
                                return (
                                    SourceRecord(
                                        source_type=SourceKind.URL,
                                        source_ref=current_url,
                                        status=RetrievalStatus.BLOCKED_REDIRECT,
                                        http_status=resp.status_code,
                                        error_message=f"Redirect limit exceeded ({max_hops} hops).",
                                    ),
                                    None,
                                )
                            current_url = urljoin(current_url, loc)
                            hops += 1
                            continue

                        ctype = (resp.headers.get("content-type") or "").split(";")[0].strip().lower()
                        if resp.status_code == 404:
                            return (
                                SourceRecord(
                                    source_type=SourceKind.URL,
                                    source_ref=current_url,
                                    status=RetrievalStatus.NOT_FOUND,
                                    http_status=404,
                                    content_type=ctype or None,
                                ),
                                None,
                            )
                        if resp.status_code >= 400:
                            return (
                                SourceRecord(
                                    source_type=SourceKind.URL,
                                    source_ref=current_url,
                                    status=RetrievalStatus.FAILED,
                                    http_status=resp.status_code,
                                    content_type=ctype or None,
                                    error_message=f"HTTP {resp.status_code}",
                                ),
                                None,
                            )

                        # Reject HTML Swagger UI pages explicitly instead of misparsing HTML as schema
                        if "text/html" in ctype or "application/xhtml" in ctype:
                            return (
                                SourceRecord(
                                    source_type=SourceKind.URL,
                                    source_ref=current_url,
                                    status=RetrievalStatus.UNSUPPORTED_CONTENT_TYPE,
                                    http_status=resp.status_code,
                                    content_type=ctype,
                                    error_message="HTML response looks like documentation UI rather than machine-readable schema.",
                                ),
                                None,
                            )

                        if ctype and not any(allowed in ctype for allowed in _ALLOWED_SPEC_CONTENT_TYPES):
                            # Check content if generic binary/octet-stream omitted
                            if "octet-stream" not in ctype:
                                return (
                                    SourceRecord(
                                        source_type=SourceKind.URL,
                                        source_ref=current_url,
                                        status=RetrievalStatus.UNSUPPORTED_CONTENT_TYPE,
                                        http_status=resp.status_code,
                                        content_type=ctype,
                                        error_message=f"Unsupported content-type '{ctype}' for API specification.",
                                    ),
                                    None,
                                )

                        chunks: List[bytes] = []
                        total = 0
                        async for chunk in resp.aiter_bytes():
                            total += len(chunk)
                            if total > config.max_spec_size_bytes:
                                return (
                                    SourceRecord(
                                        source_type=SourceKind.URL,
                                        source_ref=current_url,
                                        status=RetrievalStatus.SIZE_EXCEEDED,
                                        http_status=resp.status_code,
                                        content_type=ctype or None,
                                        byte_size=total,
                                        error_message=f"Response exceeds max_spec_size_bytes ({config.max_spec_size_bytes}).",
                                    ),
                                    None,
                                )
                            chunks.append(chunk)

                        body_text = b"".join(chunks).decode("utf-8", errors="replace")
                        return (
                            SourceRecord(
                                source_type=SourceKind.URL,
                                source_ref=current_url,
                                status=RetrievalStatus.FETCHED,
                                http_status=resp.status_code,
                                content_type=ctype or None,
                                byte_size=total,
                            ),
                            body_text,
                        )
                except Exception as exc:
                    return (
                        SourceRecord(
                            source_type=SourceKind.URL,
                            source_ref=current_url,
                            status=RetrievalStatus.FAILED,
                            error_message=str(exc),
                        ),
                        None,
                    )

    async def probe_candidates(
        self,
        target: str,
        config: ApiSchemaConfig,
        *,
        is_cancelled: Optional[Callable[[], bool]] = None,
    ) -> List[Tuple[SourceRecord, Optional[str]]]:
        """Bounded opt-in GET discovery across configured well-known schema paths."""
        if not (config.enable_retrieval and config.enable_candidate_probing):
            return []

        origin = _target_origin(target)
        if not origin:
            return []

        raw_paths = config.candidate_paths or STAGE35_CANDIDATE_PATHS
        bounded_paths = raw_paths[: config.max_candidate_paths]
        sem = asyncio.Semaphore(config.max_concurrency)

        async def _probe_one(path: str) -> Tuple[SourceRecord, Optional[str]]:
            async with sem:
                full_url = urljoin(origin + "/", path.lstrip("/"))
                return await self.fetch_url(full_url, config, is_cancelled=is_cancelled)

        tasks = [_probe_one(p) for p in bounded_paths]
        return await asyncio.gather(*tasks)
