"""
ReconX Stage 37 — Passive Multi-Stage Application, Asset, Client, Call-Site & Spec Ingestor.

Passively harvests Stages 24, 30, 31, 32, 33, 34, 35, and 36 data (plus optional
inline JS/page evidence) and extracts static API clients, base URLs, call sites,
and dynamic constructions without ever executing requests or evaluating scripts.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urlsplit

from reconx.core.api_intelligence.models import ApiEndpoint, ApiEndpointGroup
from reconx.core.api_intelligence.service import api_intel_service
from reconx.core.api_parameters.models import ParameterRecord
from reconx.core.api_parameters.service import api_param_service
from reconx.core.api_schema.models import NormalizedOperation
from reconx.core.api_schema.service import api_schema_service
from reconx.core.app_communication.models import (
    AppCommConfig,
    ApplicationIdentity,
    DynamicReferenceClassification,
    EvidenceState,
    FrontendApiCallSiteRecord,
    FrontendApiClientRecord,
    FrontendAssetIdentity,
    PageIdentity,
)
from reconx.core.app_communication.security import (
    hosts_match_boundary,
    normalize_host_idn,
    parse_origin_parts,
    redact_excerpt,
    redact_header_names_only,
    sanitize_source_location,
)
from reconx.core.app_structure.service import application_structure_service
from reconx.core.assets.service import asset_intelligence_service
from reconx.core.http.models import HttpResponseObservation
from reconx.core.js_discovery.service import js_discovery_service
from reconx.core.js_endpoints.service import js_endpoint_service


# Static JS API client / base URL patterns
_AXIOS_CREATE_RE = re.compile(
    r"(?:const|let|var)\s+(?P<cname>[A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*axios\.create\s*\(\s*\{",
    re.IGNORECASE,
)
_BASE_URL_CONST_RE = re.compile(
    r"(?:const|let|var)\s+(?P<cname>[A-Za-z_$]*(?:API_BASE|API_ROOT|ROOT_URL|BASE_URL|API_URL|ENDPOINT_BASE|API_ORIGIN)[A-Za-z0-9_$]*)\s*=\s*['\"`](?P<val>[^'\"`]{1,250})['\"`]",
    re.IGNORECASE,
)
_BASE_URL_PROP_RE = re.compile(
    r"\bbaseURL\s*:\s*(?:['\"`](?P<qval>[^'\"`]{1,250})['\"`]|(?P<ival>[A-Za-z_$][A-Za-z0-9_$]*))",
    re.IGNORECASE,
)


def _extract_brace_body(text: str, open_brace_idx: int, max_scan: int = 1200) -> str:
    """Extract balanced `{ ... }` body safely without exponential backtracking."""
    depth = 0
    end_limit = min(len(text), open_brace_idx + max_scan)
    for idx in range(open_brace_idx, end_limit):
        ch = text[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace_idx + 1 : idx]
    return text[open_brace_idx + 1 : end_limit]
_HEADERS_KEYS_RE = re.compile(r"\bheaders\s*:\s*\{(?P<body>[^}]{0,400})\}", re.IGNORECASE)
_HEADER_KEY_RE = re.compile(r"['\"]?([A-Za-z0-9\-_]{2,64})['\"]?\s*:")
_CONTENT_TYPE_RE = re.compile(r"content-type['\"]?\s*:\s*['\"]([^'\"]{3,100})['\"]", re.IGNORECASE)

# Call-site patterns preserving client library & dynamic fidelity
_FETCH_RE = re.compile(r"\bfetch\s*\(\s*(?P<arg>[^,\)]{1,260})(?:,\s*\{(?P<opts>[^}]{0,300})\})?", re.IGNORECASE)
_CLIENT_CALL_RE = re.compile(
    r"\b(?P<client>axios|\$|\$\.ajax|ky|got|this\.http|httpClient|[A-Za-z_$][A-Za-z0-9_$]*)\.(?P<method>get|post|put|delete|patch|head|options|ajax|request)\s*\(\s*(?P<arg>[^,\)]{1,260})",
    re.IGNORECASE,
)
_XHR_OPEN_RE = re.compile(
    r"\.open\s*\(\s*['\"](?P<method>[A-Za-z]+)['\"]\s*,\s*(?P<arg>[^,\)]{1,260})",
    re.IGNORECASE,
)
_WS_RE = re.compile(r"new\s+WebSocket\s*\(\s*(?P<arg>[^,\)]{1,240})", re.IGNORECASE)
_SSE_RE = re.compile(r"new\s+EventSource\s*\(\s*(?P<arg>[^,\)]{1,240})", re.IGNORECASE)
_METHOD_OPT_RE = re.compile(r"\bmethod\s*:\s*['\"]([A-Za-z]+)['\"]", re.IGNORECASE)


def _strip_quotes(expr: str) -> str:
    s = expr.strip()
    if len(s) >= 2 and s[0] in ("'", '"', "`") and s[-1] == s[0]:
        return s[1:-1]
    return s


def classify_dynamic_expression(raw_arg: str, const_map: Dict[str, str], max_depth: int = 12) -> Tuple[str, DynamicReferenceClassification]:
    """Resolve static literals / safe constants and classify dynamic/partial expressions honestly."""
    arg = raw_arg.strip()[:260]
    if not arg:
        return "", DynamicReferenceClassification.UNRESOLVED

    # Quoted string literal
    if (arg.startswith("'") and arg.endswith("'")) or (arg.startswith('"') and arg.endswith('"')):
        return _strip_quotes(arg), DynamicReferenceClassification.FULLY_RESOLVED_STATIC

    # Template literal `...${...}...`
    if arg.startswith("`") and arg.endswith("`"):
        inner = arg[1:-1]
        if "${" not in inner:
            return inner, DynamicReferenceClassification.FULLY_RESOLVED_STATIC
        # Safe static substitution up to depth
        unresolved = False

        def _repl(m: re.Match) -> str:
            nonlocal unresolved
            ident = m.group(1).strip()
            if ident in const_map:
                return const_map[ident]
            unresolved = True
            return f"{{{ident}}}"

        resolved = re.sub(r"\$\{([^}]{1,80})\}", _repl, inner)
        if not unresolved:
            return resolved, DynamicReferenceClassification.FULLY_RESOLVED_STATIC
        prefix = resolved.split("{", 1)[0]
        if prefix and prefix != "/":
            return resolved, DynamicReferenceClassification.DYNAMIC_KNOWN_PREFIX
        return resolved, DynamicReferenceClassification.PARTIALLY_RESOLVED

    # Concatenation: PREFIX + "/users" or "/v1/" + id
    if "+" in arg:
        parts = [p.strip() for p in arg.split("+")[:max_depth]]
        built: List[str] = []
        unresolved = False
        for part in parts:
            if (part.startswith("'") and part.endswith("'")) or (part.startswith('"') and part.endswith('"')):
                built.append(_strip_quotes(part))
            elif part in const_map:
                built.append(const_map[part])
            else:
                unresolved = True
                built.append(f"{{{part}}}")
        joined = "".join(built)
        if not unresolved:
            return joined, DynamicReferenceClassification.FULLY_RESOLVED_STATIC
        prefix = joined.split("{", 1)[0]
        if prefix and prefix.startswith("/"):
            return joined, DynamicReferenceClassification.DYNAMIC_KNOWN_PREFIX
        return joined, DynamicReferenceClassification.PARTIALLY_RESOLVED

    # Bare identifier resolved via static constant
    if arg in const_map:
        return const_map[arg], DynamicReferenceClassification.FULLY_RESOLVED_STATIC

    return arg, DynamicReferenceClassification.DYNAMIC_UNKNOWN_TARGET


class StageCommunicationIngestor:
    """Passively assembles all upstream Stage 24–36 entities within strict app boundaries."""

    def collect_all(
        self,
        *,
        target: str,
        config: AppCommConfig,
        stage30_snapshot_id: Optional[str] = None,
        stage31_session_id: Optional[str] = None,
        stage32_session_id: Optional[str] = None,
        stage33_session_id: Optional[str] = None,
        stage34_session_id: Optional[str] = None,
        stage35_session_id: Optional[str] = None,
        stage36_session_id: Optional[str] = None,
        http_observations: Optional[List[HttpResponseObservation]] = None,
        raw_js_sources: Optional[List[Tuple[str, str]]] = None,
        raw_pages: Optional[List[Dict[str, Any]]] = None,
        is_cancelled: Optional[Callable[[], bool]] = None,
    ) -> Dict[str, Any]:
        _cancelled = is_cancelled or (lambda: False)
        seed_origin, seed_host, seed_port, _ = parse_origin_parts(target)
        wildcard = target.strip() in ("*", "all", "default", "inline", "local")

        apps_by_origin: Dict[str, ApplicationIdentity] = {}
        pages_by_norm: Dict[str, PageIdentity] = {}
        assets_by_norm: Dict[str, FrontendAssetIdentity] = {}
        clients: List[FrontendApiClientRecord] = []
        call_sites: List[FrontendApiCallSiteRecord] = []
        endpoints: Dict[str, ApiEndpoint] = {}
        api_groups: Dict[str, ApiEndpointGroup] = {}
        spec_ops: List[Tuple[str, NormalizedOperation, str]] = []
        param_records: List[ParameterRecord] = []

        def ensure_app(origin_or_url: str, name_hint: Optional[str] = None, stage: str = "stage30") -> ApplicationIdentity:
            orig, h, port, _ = parse_origin_parts(origin_or_url, seed_host)
            key = orig or f"https://{seed_host}"
            if key not in apps_by_origin:
                apps_by_origin[key] = ApplicationIdentity(
                    name=name_hint or h or seed_host,
                    origin=key,
                    host=h or seed_host,
                    port=port,
                    base_url=key,
                    source_stage=stage,
                )
            return apps_by_origin[key]

        def ensure_asset(url: str, app: ApplicationIdentity, **kwargs: Any) -> FrontendAssetIdentity:
            norm = sanitize_source_location(url) or url
            if norm not in assets_by_norm:
                assets_by_norm[norm] = FrontendAssetIdentity(
                    app_id=app.app_id,
                    original_url=sanitize_source_location(url),
                    normalized_url=norm,
                    asset_type=kwargs.get("asset_type", "javascript"),
                    content_hash=kwargs.get("content_hash"),
                    framework=kwargs.get("framework"),
                    chunk_type=kwargs.get("chunk_type"),
                    sourcemap_url=sanitize_source_location(kwargs.get("sourcemap_url")) if kwargs.get("sourcemap_url") else None,
                    hosting_classification=kwargs.get("hosting_classification", "same_origin"),
                    is_third_party=bool(kwargs.get("is_third_party", False)),
                )
            a = assets_by_norm[norm]
            for pid in kwargs.get("page_ids", []):
                if pid not in a.page_ids:
                    a.page_ids.append(pid)
            return a

        # Ensure primary target application exists even before optional stages
        primary_app = ensure_app(seed_origin or f"https://{seed_host}", name_hint=seed_host, stage="seed")

        # 1. Stage 30 — Application Boundaries, Pages & Resources
        s30_snaps = []
        if stage30_snapshot_id:
            s = application_structure_service.get_snapshot(stage30_snapshot_id)
            if s:
                s30_snaps = [s]
        else:
            for s in application_structure_service.list_snapshots():
                _, s_host, _, _ = parse_origin_parts(s.target)
                if wildcard or hosts_match_boundary(s_host, seed_host):
                    s30_snaps.append(s)

        for snap in s30_snaps:
            if _cancelled():
                break
            snap_app = ensure_app(snap.target, name_hint=snap.target, stage="stage30")
            for p in application_structure_service.get_pages(snap.snapshot_id):
                p_app = ensure_app(p.origin or p.normalized_url, name_hint=p.hostname, stage="stage30")
                pkey = f"{p_app.app_id}::{p.normalized_url}"
                if pkey not in pages_by_norm:
                    pages_by_norm[pkey] = PageIdentity(
                        app_id=p_app.app_id,
                        original_url=sanitize_source_location(p.original_url),
                        normalized_url=sanitize_source_location(p.normalized_url),
                        page_path=p.path or "/",
                        classification=p.component_category.value,
                        title=(p.title or "")[:200] or None,
                        discovery_source="stage30",
                        referenced_assets=[sanitize_source_location(r) for r in p.referenced_resources],
                    )
                page_obj = pages_by_norm[pkey]
                for res_url in p.referenced_resources:
                    if ".js" in res_url.lower() or "script" in res_url.lower():
                        ensure_asset(res_url, p_app, page_ids=[page_obj.page_id])
            for res in application_structure_service.get_resources(snap.snapshot_id):
                if "script" in (res.resource_category or "").lower() or ".js" in res.url.lower():
                    ensure_asset(res.url, snap_app, content_hash=res.content_hash)

        # Optional caller-supplied raw pages (accepts dict, (url, title) tuple, or URL string)
        for rp in (raw_pages or []):
            if isinstance(rp, dict):
                p_url = str(rp.get("url") or "")
                p_cls = str(rp.get("classification") or "content_page")
                p_title = str(rp.get("title") or "")[:200] or None
                p_assets = list(rp.get("assets") or [])
            elif isinstance(rp, (tuple, list)):
                p_url = str(rp[0] or "") if len(rp) > 0 else ""
                p_title = str(rp[1] or "")[:200] if len(rp) > 1 and rp[1] else None
                p_cls = str(rp[2] or "content_page") if len(rp) > 2 else "content_page"
                p_assets = list(rp[3]) if len(rp) > 3 and rp[3] else []
            else:
                p_url = str(rp or "")
                p_cls = "content_page"
                p_title = None
                p_assets = []
            if not p_url:
                continue
            p_app = ensure_app(p_url, stage="manual_page")
            _, _, _, p_path = parse_origin_parts(p_url)
            pkey = f"{p_app.app_id}::{sanitize_source_location(p_url)}"
            p_obj = pages_by_norm.setdefault(
                pkey,
                PageIdentity(
                    app_id=p_app.app_id,
                    original_url=sanitize_source_location(p_url),
                    normalized_url=sanitize_source_location(p_url),
                    page_path=p_path,
                    classification=p_cls,
                    title=p_title,
                    discovery_source="manual",
                    referenced_assets=[sanitize_source_location(x) for x in p_assets],
                ),
            )
            for asset_u in p_assets:
                ensure_asset(asset_u, p_app, page_ids=[p_obj.page_id])

        # 2. Stage 31 — Web Assets
        s31_sessions = []
        if stage31_session_id and stage31_session_id in asset_intelligence_service._sessions:
            s31_sessions = [asset_intelligence_service._sessions[stage31_session_id]]
        else:
            for s in asset_intelligence_service._sessions.values():
                _, s_host, _, _ = parse_origin_parts(s.target)
                if wildcard or hosts_match_boundary(s_host, seed_host):
                    s31_sessions.append(s)
        for s31 in s31_sessions:
            for a in s31.assets:
                if a.category.value in ("javascript", "bundle_chunk", "source_map", "third_party_lib") or ".js" in a.url.lower():
                    a_app = ensure_app(a.origin or s31.target, name_hint=a.hostname, stage="stage31")
                    ensure_asset(
                        a.url,
                        a_app,
                        asset_type=a.subtype.value,
                        content_hash=a.hash_sha256,
                        hosting_classification=a.hosting_type.value,
                        is_third_party=a.is_third_party,
                        framework=", ".join(a.libraries[:3]) if a.libraries else None,
                    )

        # 3. Stage 32 — JavaScript Asset Discovery
        s32_sessions = []
        if stage32_session_id:
            s = js_discovery_service.get_session(stage32_session_id)
            if s:
                s32_sessions = [s]
        else:
            for s in js_discovery_service._sessions.values():
                _, s_host, _, _ = parse_origin_parts(s.target)
                if wildcard or hosts_match_boundary(s_host, seed_host):
                    s32_sessions.append(s)
        for s32 in s32_sessions:
            for item in s32.items:
                item_app = ensure_app(item.origin or s32.target, name_hint=item.hostname, stage="stage32")
                p_ids = [
                    pages_by_norm[f"{item_app.app_id}::{sanitize_source_location(pu)}"].page_id
                    for pu in item.referring_pages
                    if f"{item_app.app_id}::{sanitize_source_location(pu)}" in pages_by_norm
                ]
                ensure_asset(
                    item.url,
                    item_app,
                    asset_type=item.script_category.value,
                    content_hash=item.hash_sha256,
                    framework=item.framework if item.framework != "unknown" else None,
                    chunk_type=item.script_category.value,
                    sourcemap_url=item.source_map_url,
                    hosting_classification=item.hosting_classification.value,
                    is_third_party=item.hosting_classification.value in ("third_party_hosted", "external_provider"),
                    page_ids=p_ids,
                )

        # 4. Stage 33 — JavaScript Endpoints, Call Sites, GraphQL, WebSockets
        if config.enable_static_ref_ingestion is not False and not _cancelled():
            s33_sessions = []
            if stage33_session_id:
                s = js_endpoint_service.get_session(stage33_session_id)
                if s:
                    s33_sessions = [s]
            else:
                for s in js_endpoint_service._sessions.values():
                    _, s_host, _, _ = parse_origin_parts(s.target)
                    if wildcard or hosts_match_boundary(s_host, seed_host):
                        s33_sessions.append(s)

            for s33 in s33_sessions:
                s33_app = ensure_app(s33.target, name_hint=s33.target, stage="stage33")
                params_by_ep: Dict[str, List[str]] = {}
                for jp in s33.parameters:
                    params_by_ep.setdefault(jp.endpoint_id, []).append(jp.param_name)

                for ep in s33.endpoints[: config.max_source_references]:
                    asset = ensure_asset(ep.source_script_url, s33_app)
                    res_cls = DynamicReferenceClassification.FULLY_RESOLVED_STATIC
                    if ep.resolution_status.value == "partially_resolved":
                        res_cls = DynamicReferenceClassification.PARTIALLY_RESOLVED
                    elif ep.resolution_status.value == "unresolved":
                        res_cls = DynamicReferenceClassification.UNRESOLVED
                    call_sites.append(
                        FrontendApiCallSiteRecord(
                            app_id=asset.app_id,
                            asset_id=asset.asset_id,
                            library=ep.http_client.value if hasattr(ep.http_client, "value") else str(ep.http_client),
                            static_pattern=ep.extraction_method.value if hasattr(ep.extraction_method, "value") else "ast",
                            raw_expression_redacted=redact_excerpt(ep.raw_reference, max_len=config.max_evidence_excerpt_length),
                            referenced_endpoint=ep.normalized_endpoint or ep.raw_reference,
                            http_method=(ep.http_method or "").upper() or None,
                            resolution_classification=res_cls,
                            confidence=float(ep.confidence),
                            evidence_state=EvidenceState.STATIC_REFERENCE_DISCOVERED,
                            source_location=sanitize_source_location(ep.source_script_url),
                            source_line=ep.source_line,
                            parameter_names=params_by_ep.get(ep.endpoint_id, []) + list(ep.query_parameters) + list(ep.path_parameters),
                        )
                    )
                    if ep.http_client.value not in ("none", "unknown", ""):
                        clients.append(
                            FrontendApiClientRecord(
                                app_id=asset.app_id,
                                asset_id=asset.asset_id,
                                library=ep.http_client.value,
                                client_name=ep.http_client.value,
                                configured_base_url=None,
                                default_header_names=redact_header_names_only(ep.headers_referenced),
                                default_content_type=ep.content_type_referenced,
                                source_location=sanitize_source_location(ep.source_script_url),
                                source_line=ep.source_line,
                            )
                        )

                for ws in s33.websocket_refs:
                    asset = ensure_asset(ws.source_script_url, s33_app)
                    call_sites.append(
                        FrontendApiCallSiteRecord(
                            app_id=asset.app_id,
                            asset_id=asset.asset_id,
                            library="websocket" if ws.protocol.value in ("ws", "wss") else "eventsource",
                            static_pattern="constructor",
                            raw_expression_redacted=redact_excerpt(ws.url, max_len=config.max_evidence_excerpt_length),
                            referenced_endpoint=ws.url,
                            http_method="GET",
                            resolution_classification=DynamicReferenceClassification.FULLY_RESOLVED_STATIC,
                            confidence=0.90,
                            evidence_state=EvidenceState.STATIC_REFERENCE_DISCOVERED,
                            source_location=sanitize_source_location(ws.source_script_url),
                            source_line=ws.source_line,
                        )
                    )

                for gql in s33.graphql_refs:
                    asset = ensure_asset(gql.source_script_url, s33_app)
                    call_sites.append(
                        FrontendApiCallSiteRecord(
                            app_id=asset.app_id,
                            asset_id=asset.asset_id,
                            library="graphql",
                            static_pattern=f"graphql_{gql.operation_type.value}",
                            raw_expression_redacted=redact_excerpt(gql.raw_document_snippet or gql.operation_name or "/graphql", max_len=config.max_evidence_excerpt_length),
                            referenced_endpoint=gql.endpoint_url or "/graphql",
                            http_method="POST",
                            resolution_classification=DynamicReferenceClassification.FULLY_RESOLVED_STATIC,
                            confidence=float(gql.confidence),
                            evidence_state=EvidenceState.STATIC_REFERENCE_DISCOVERED,
                            source_location=sanitize_source_location(gql.source_script_url),
                            source_line=gql.source_line,
                        )
                    )

        # 5. Direct Raw JS Sources (client init baseURLs + static/dynamic call sites)
        for script_url, js_code in (raw_js_sources or []):
            if _cancelled():
                break
            asset_app = ensure_app(script_url if "://" in script_url else seed_origin, stage="manual_js")
            asset = ensure_asset(script_url, asset_app)
            self._extract_clients_and_call_sites_from_js(
                js_code=js_code,
                asset=asset,
                script_url=script_url,
                config=config,
                clients_out=clients,
                call_sites_out=call_sites,
            )

        # 6. Stage 34 — Backend API Endpoints & Groups (Reused without duplication!)
        s34_sessions = []
        if stage34_session_id:
            s = api_intel_service.get_session(stage34_session_id)
            if s:
                s34_sessions = [s]
        else:
            for meta in api_intel_service.list_sessions():
                s = api_intel_service.get_session(meta["session_id"])
                if s:
                    _, s_host, _, _ = parse_origin_parts(s.target)
                    if wildcard or hosts_match_boundary(s_host, seed_host):
                        s34_sessions.append(s)
        for s34 in s34_sessions:
            for ep in s34.endpoints:
                endpoints[ep.endpoint_id] = ep
            for grp in s34.groups:
                api_groups[grp.group_id] = grp

        # 7. Stage 35 — API Specifications & Operations
        if config.enable_spec_correlation is not False:
            s35_sessions = []
            if stage35_session_id:
                s = api_schema_service.get_session(stage35_session_id)
                if s:
                    s35_sessions = [s]
            else:
                for sm in api_schema_service.list_sessions(limit=50):
                    s = api_schema_service.get_session(sm["session_id"])
                    if s:
                        _, s_host, _, _ = parse_origin_parts(s.target)
                        if wildcard or hosts_match_boundary(s_host, seed_host):
                            s35_sessions.append(s)
            for s35 in s35_sessions:
                for doc in s35.specs:
                    srv = doc.servers[0].resolved_base_url if doc.servers else s35.target
                    for op in doc.operations:
                        spec_ops.append((doc.spec_id, op, srv))

        # 8. Stage 36 — API Parameter Intelligence
        s36_sessions = []
        if stage36_session_id:
            s = api_param_service.get_session(stage36_session_id)
            if s:
                s36_sessions = [s]
        else:
            for sm in api_param_service.list_sessions(limit=50):
                s = api_param_service.get_session(sm["session_id"])
                if s:
                    _, s_host, _, _ = parse_origin_parts(s.target)
                    if wildcard or hosts_match_boundary(s_host, seed_host):
                        s36_sessions.append(s)
        for s36 in s36_sessions:
            param_records.extend(s36.parameters)

        return {
            "applications": list(apps_by_origin.values()),
            "pages": list(pages_by_norm.values()),
            "assets": list(assets_by_norm.values()),
            "clients": clients,
            "call_sites": call_sites,
            "endpoints": list(endpoints.values()),
            "api_groups": list(api_groups.values()),
            "spec_operations": spec_ops,
            "parameters": param_records,
            "http_observations": list(http_observations or []) if config.enable_http_observation_correlation is not False else [],
        }

    def _extract_clients_and_call_sites_from_js(
        self,
        *,
        js_code: str,
        asset: FrontendAssetIdentity,
        script_url: str,
        config: AppCommConfig,
        clients_out: List[FrontendApiClientRecord],
        call_sites_out: List[FrontendApiCallSiteRecord],
    ) -> None:
        const_map: Dict[str, str] = {}
        for bm in _BASE_URL_CONST_RE.finditer(js_code):
            const_map[bm.group("cname")] = bm.group("val")

        client_map: Dict[str, FrontendApiClientRecord] = {}
        if config.enable_client_config_analysis is not False:
            for cm in _AXIOS_CREATE_RE.finditer(js_code):
                cname = cm.group("cname")
                brace_pos = cm.end() - 1
                body = _extract_brace_body(js_code, brace_pos)
                line_no = js_code.count("\n", 0, cm.start()) + 1
                bu_m = _BASE_URL_PROP_RE.search(body)
                base_url = None
                if bu_m:
                    base_url = bu_m.group("qval") or const_map.get(bu_m.group("ival") or "")
                hdr_names: List[str] = []
                hm = _HEADERS_KEYS_RE.search(body)
                if hm:
                    hdr_names = redact_header_names_only([k.group(1) for k in _HEADER_KEY_RE.finditer(hm.group("body"))])
                ct_m = _CONTENT_TYPE_RE.search(body)
                rec = FrontendApiClientRecord(
                    app_id=asset.app_id,
                    asset_id=asset.asset_id,
                    library="axios",
                    client_name=cname,
                    configured_base_url=sanitize_source_location(base_url) if base_url else None,
                    default_header_names=hdr_names,
                    default_content_type=ct_m.group(1) if ct_m else None,
                    evidence_state=EvidenceState.CLIENT_CONFIG_DISCOVERED,
                    source_location=sanitize_source_location(script_url),
                    source_line=line_no,
                )
                clients_out.append(rec)
                client_map[cname] = rec

            # Fallback global baseURL constant record when standalone client exists without axios.create
            for cname, bval in const_map.items():
                if cname not in client_map:
                    clients_out.append(
                        FrontendApiClientRecord(
                            app_id=asset.app_id,
                            asset_id=asset.asset_id,
                            library="config_constant",
                            client_name=cname,
                            configured_base_url=sanitize_source_location(bval),
                            evidence_state=EvidenceState.CLIENT_CONFIG_DISCOVERED,
                            source_location=sanitize_source_location(script_url),
                        )
                    )

        cap = config.max_call_sites_per_asset
        added_cs = 0

        # 1. fetch(...)
        for fm in _FETCH_RE.finditer(js_code):
            if added_cs >= cap:
                break
            resolved, rcls = classify_dynamic_expression(fm.group("arg"), const_map, config.max_expression_depth)
            if config.enable_dynamic_ref_analysis is False and rcls != DynamicReferenceClassification.FULLY_RESOLVED_STATIC:
                continue
            opts = fm.group("opts") or ""
            mm = _METHOD_OPT_RE.search(opts)
            line_no = js_code.count("\n", 0, fm.start()) + 1
            call_sites_out.append(
                FrontendApiCallSiteRecord(
                    app_id=asset.app_id,
                    asset_id=asset.asset_id,
                    library="fetch",
                    static_pattern="fetch_call",
                    raw_expression_redacted=redact_excerpt(fm.group(0), max_len=config.max_evidence_excerpt_length, custom_sensitive=config.sensitive_parameter_names),
                    referenced_endpoint=sanitize_source_location(resolved),
                    http_method=mm.group(1).upper() if mm else "GET",
                    resolution_classification=rcls,
                    confidence=0.92 if rcls == DynamicReferenceClassification.FULLY_RESOLVED_STATIC else 0.58,
                    source_location=sanitize_source_location(script_url),
                    source_line=line_no,
                )
            )
            added_cs += 1

        # 2. Client instance calls (axios.get, apiClient.post, $.ajax, ky.get, this.http.get, etc.)
        for cm in _CLIENT_CALL_RE.finditer(js_code):
            if added_cs >= cap:
                break
            cvar = cm.group("client")
            fn = cm.group("method").lower()
            raw_arg = cm.group("arg")
            if raw_arg.strip().startswith("{"):
                continue
            resolved, rcls = classify_dynamic_expression(raw_arg, const_map, config.max_expression_depth)
            if config.enable_dynamic_ref_analysis is False and rcls != DynamicReferenceClassification.FULLY_RESOLVED_STATIC:
                continue
            matched_client = client_map.get(cvar)
            lib = (
                "axios"
                if (matched_client or "axios" in cvar.lower())
                else ("jquery_ajax" if "$" in cvar else ("ky" if cvar == "ky" else ("got" if cvar == "got" else ("angular_http" if "http" in cvar.lower() else "custom_client"))))
            )
            http_m = None if fn in ("ajax", "request") else fn.upper()
            line_no = js_code.count("\n", 0, cm.start()) + 1
            call_sites_out.append(
                FrontendApiCallSiteRecord(
                    app_id=asset.app_id,
                    asset_id=asset.asset_id,
                    client_id=matched_client.client_id if matched_client else None,
                    library=lib,
                    static_pattern=f"{cvar}.{fn}",
                    raw_expression_redacted=redact_excerpt(cm.group(0), max_len=config.max_evidence_excerpt_length, custom_sensitive=config.sensitive_parameter_names),
                    referenced_endpoint=sanitize_source_location(resolved),
                    http_method=http_m,
                    resolution_classification=rcls,
                    confidence=0.90 if rcls == DynamicReferenceClassification.FULLY_RESOLVED_STATIC else 0.55,
                    source_location=sanitize_source_location(script_url),
                    source_line=line_no,
                )
            )
            added_cs += 1

        # 3. XMLHttpRequest.open(method, url)
        for xm in _XHR_OPEN_RE.finditer(js_code):
            if added_cs >= cap:
                break
            resolved, rcls = classify_dynamic_expression(xm.group("arg"), const_map, config.max_expression_depth)
            line_no = js_code.count("\n", 0, xm.start()) + 1
            call_sites_out.append(
                FrontendApiCallSiteRecord(
                    app_id=asset.app_id,
                    asset_id=asset.asset_id,
                    library="xmlhttprequest",
                    static_pattern="xhr.open",
                    raw_expression_redacted=redact_excerpt(xm.group(0), max_len=config.max_evidence_excerpt_length),
                    referenced_endpoint=sanitize_source_location(resolved),
                    http_method=xm.group("method").upper(),
                    resolution_classification=rcls,
                    confidence=0.90 if rcls == DynamicReferenceClassification.FULLY_RESOLVED_STATIC else 0.55,
                    source_location=sanitize_source_location(script_url),
                    source_line=line_no,
                )
            )
            added_cs += 1

        # 4. WebSocket & EventSource constructors
        for pat, lib_name in ((_WS_RE, "websocket"), (_SSE_RE, "eventsource")):
            for pm in pat.finditer(js_code):
                if added_cs >= cap:
                    break
                resolved, rcls = classify_dynamic_expression(pm.group("arg"), const_map, config.max_expression_depth)
                line_no = js_code.count("\n", 0, pm.start()) + 1
                call_sites_out.append(
                    FrontendApiCallSiteRecord(
                        app_id=asset.app_id,
                        asset_id=asset.asset_id,
                        library=lib_name,
                        static_pattern=f"new_{lib_name}",
                        raw_expression_redacted=redact_excerpt(pm.group(0), max_len=config.max_evidence_excerpt_length),
                        referenced_endpoint=sanitize_source_location(resolved),
                        http_method="GET",
                        resolution_classification=rcls,
                        confidence=0.91,
                        source_location=sanitize_source_location(script_url),
                        source_line=line_no,
                    )
                )
                added_cs += 1
