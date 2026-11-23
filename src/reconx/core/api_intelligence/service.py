"""ReconX Stage 34 — API Endpoint Intelligence Service.

Central orchestrator for multi-source API endpoint discovery, canonical normalization,
method inference, logical service grouping, safe read-only validation, and multi-format exports.
"""

from __future__ import annotations

import asyncio
import csv
import io
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlsplit

from reconx.core.api_intelligence.catalogue import STAGE34_PROFILES
from reconx.core.api_intelligence.grouping import EndpointGroupManager
from reconx.core.api_intelligence.history import ApiTemporalDiffTracker
from reconx.core.api_intelligence.methods import MethodInferenceEngine
from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ApiEndpointCategory,
    ApiEndpointDiff,
    ApiEndpointGroup,
    ApiIntelligenceConfig,
    ApiIntelligenceSession,
    ApiStyle,
    ResolutionFidelity,
    ValidationStatus,
)
from reconx.core.api_intelligence.normalizer import CanonicalEndpointNormalizer
from reconx.core.api_intelligence.validator import SafeEndpointValidator
from reconx.core.js_endpoints.service import js_endpoint_service

logger = logging.getLogger("reconx.core.api_intelligence.service")


class ApiIntelligenceService:
    """Central singleton engine for API endpoint intelligence."""

    _instance: Optional[ApiIntelligenceService] = None

    def __new__(cls) -> ApiIntelligenceService:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._sessions = {}
        return cls._instance

    def __init__(self) -> None:
        if not hasattr(self, "_sessions"):
            self._sessions: Dict[str, ApiIntelligenceSession] = {}

    def get_profiles(self) -> Dict[str, Dict[str, Any]]:
        """Return available execution profiles for Stage 34."""
        return STAGE34_PROFILES

    async def discover_endpoints(
        self,
        config: ApiIntelligenceConfig,
        stage33_session_id: Optional[str] = None,
        raw_urls: Optional[List[str]] = None,
    ) -> ApiIntelligenceSession:
        """Execute full API endpoint intelligence pipeline."""
        session_id = f"api_sess_{uuid.uuid4().hex[:12]}"
        logger.info(f"Starting API Endpoint Intelligence session {session_id} for {config.target}")

        target_netloc = urlsplit(config.target).netloc or config.target
        target_domain = target_netloc.split(":")[0]

        discovered_candidates: List[Dict[str, Any]] = []

        # 1. Ingest from raw_urls if provided
        if raw_urls:
            for u in raw_urls:
                discovered_candidates.append({
                    "raw_url": u,
                    "method": None,
                    "provenance": "input_raw",
                    "auth": False,
                })

        # 2. Ingest from Stage 33 JS endpoint extractions
        if config.include_js_endpoints:
            try:
                s33_sessions = []
                if stage33_session_id:
                    s = js_endpoint_service.get_session(stage33_session_id)
                    if s:
                        s33_sessions.append(s)
                else:
                    # Ingest all available Stage 33 sessions
                    s33_sessions = list(js_endpoint_service._sessions.values())

                for s33 in s33_sessions:
                    for ep in s33.endpoints:
                        discovered_candidates.append({
                            "raw_url": ep.normalized_endpoint or ep.raw_reference,
                            "method": ep.http_method,
                            "provenance": "stage33_js_endpoint",
                            "auth": ep.category == "auth_route",
                        })
            except Exception as e:
                logger.warning(f"Error ingesting Stage 33 endpoints: {e}")

        # 3. Always include seed target
        discovered_candidates.append({
            "raw_url": config.target,
            "method": "GET",
            "provenance": "seed_target",
            "auth": False,
        })

        # 4. Canonical normalization and entity building
        endpoints_map: Dict[str, ApiEndpoint] = {}

        for item in discovered_candidates:
            if len(endpoints_map) >= config.max_endpoints:
                break

            raw = item["raw_url"]
            if not raw:
                continue

            canon_url, canon_path, base_url = CanonicalEndpointNormalizer.normalize_url(
                raw, base_url=config.target if config.target.startswith("http") else f"https://{config.target}"
            )

            # Skip empty or root-only if not seed target
            if not canon_path:
                continue

            parsed_url = urlsplit(canon_url)
            host = parsed_url.hostname or target_domain

            # Style & Category
            style, category = CanonicalEndpointNormalizer.detect_style_and_category(canon_path, canon_url)

            # Version prefix & resource noun
            version = CanonicalEndpointNormalizer.extract_version_prefix(canon_path)
            resource_noun = CanonicalEndpointNormalizer.extract_resource_noun(canon_path)

            # Parameters
            params = CanonicalEndpointNormalizer.extract_parameters_from_path_and_query(
                canon_path, parsed_url.query
            )

            # Methods
            if config.enable_method_inference:
                primary_m, decl_m, obs_m, inf_m = MethodInferenceEngine.infer_methods(
                    canonical_path=canon_path,
                    declared_method=item.get("method"),
                    category=category.value,
                )
            else:
                primary_m = item.get("method") or "GET"
                decl_m = [primary_m] if item.get("method") else []
                obs_m = []
                inf_m = []

            # Resolution fidelity
            fidelity = CanonicalEndpointNormalizer.determine_resolution_fidelity(canon_path)

            # Scope boundary
            boundary, is_ext = CanonicalEndpointNormalizer.classify_scope_boundary(
                host=host,
                target_domain=target_domain,
                allow_private_ips=config.allow_private_ips,
            )

            dedup_key = f"{canon_path}:{primary_m}"
            if dedup_key in endpoints_map:
                # Merge parameters
                existing = endpoints_map[dedup_key]
                existing_param_names = {p.name for p in existing.parameters}
                for p in params:
                    if p.name not in existing_param_names:
                        existing.parameters.append(p)
                continue

            endpoint_id = f"ep_{uuid.uuid4().hex[:12]}"
            endpoints_map[dedup_key] = ApiEndpoint(
                endpoint_id=endpoint_id,
                session_id=session_id,
                raw_reference=raw,
                canonical_url=canon_url,
                canonical_path=canon_path,
                base_url=base_url,
                http_method=primary_m,
                methods_declared=decl_m,
                methods_observed=obs_m,
                methods_inferred=inf_m,
                category=category,
                style=style,
                api_version=version,
                resolution_status=fidelity,
                scope_boundary=boundary,
                is_external=is_ext,
                host=host,
                resource_noun=resource_noun,
                parameters=params,
                auth_required=item.get("auth", False),
                provenance=item.get("provenance", "stage34_api_intelligence"),
            )

        endpoints_list = list(endpoints_map.values())

        # 5. Optional Safe Read-Only Validation (GET/HEAD) with Anti-SSRF Gates
        if config.enable_validation and endpoints_list:
            validator = SafeEndpointValidator(
                timeout=config.validation_timeout,
                concurrency=config.validation_concurrency,
                allowed_methods=config.allowed_validation_methods,
                allow_private_ips=config.allow_private_ips,
            )
            # Only validate in-scope endpoints to respect scope boundaries
            in_scope_eps = [ep for ep in endpoints_list if not ep.is_external]
            await validator.validate_batch(in_scope_eps)

        # 6. Logical Grouping
        groups_list: List[ApiEndpointGroup] = []
        if config.enable_grouping and endpoints_list:
            groups_list = EndpointGroupManager.group_endpoints(session_id, endpoints_list)

        # 7. Compute statistics
        unique_paths = len({ep.canonical_path for ep in endpoints_list})
        total_params = sum(len(ep.parameters) for ep in endpoints_list)
        resolved_c = sum(1 for ep in endpoints_list if ep.resolution_status == ResolutionFidelity.FULLY_RESOLVED)
        param_c = sum(1 for ep in endpoints_list if ep.resolution_status == ResolutionFidelity.PARAMETERIZED)
        part_c = sum(1 for ep in endpoints_list if ep.resolution_status == ResolutionFidelity.PARTIALLY_RESOLVED)
        validated_c = sum(1 for ep in endpoints_list if ep.validation_status != ValidationStatus.UNVALIDATED)
        auth_c = sum(1 for ep in endpoints_list if ep.auth_required)

        session = ApiIntelligenceSession(
            session_id=session_id,
            target=config.target,
            profile=config.profile,
            status="completed",
            total_endpoints=len(endpoints_list),
            unique_paths=unique_paths,
            total_groups=len(groups_list),
            total_parameters=total_params,
            resolved_count=resolved_c,
            parameterized_count=param_c,
            partially_resolved_count=part_c,
            validated_count=validated_c,
            auth_required_count=auth_c,
            endpoints=endpoints_list,
            groups=groups_list,
            statistics={
                "category_breakdown": {
                    cat.value: sum(1 for ep in endpoints_list if ep.category == cat)
                    for cat in ApiEndpointCategory
                    if any(ep.category == cat for ep in endpoints_list)
                },
                "style_breakdown": {
                    sty.value: sum(1 for ep in endpoints_list if ep.style == sty)
                    for sty in ApiStyle
                    if any(ep.style == sty for ep in endpoints_list)
                },
                "version_breakdown": {
                    (ep.api_version or "unversioned"): sum(1 for x in endpoints_list if (x.api_version or "unversioned") == (ep.api_version or "unversioned"))
                    for ep in endpoints_list
                },
            },
            completed_at=datetime.now(timezone.utc),
        )

        self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[ApiIntelligenceSession]:
        """Retrieve stored API intelligence session."""
        return self._sessions.get(session_id)

    def list_sessions(self) -> List[Dict[str, Any]]:
        """List summary of recorded API intelligence sessions."""
        return [
            {
                "session_id": s.session_id,
                "target": s.target,
                "profile": s.profile,
                "status": s.status,
                "total_endpoints": s.total_endpoints,
                "unique_paths": s.unique_paths,
                "total_groups": s.total_groups,
                "total_parameters": s.total_parameters,
                "created_at": s.created_at.isoformat(),
            }
            for s in self._sessions.values()
        ]

    def get_endpoints(
        self,
        session_id: str,
        method: Optional[str] = None,
        category: Optional[str] = None,
        version: Optional[str] = None,
        group_id: Optional[str] = None,
    ) -> List[ApiEndpoint]:
        """Query endpoints from session with filters."""
        session = self._sessions.get(session_id)
        if not session:
            return []

        results = session.endpoints
        if method:
            results = [ep for ep in results if ep.http_method.upper() == method.upper()]
        if category:
            results = [ep for ep in results if ep.category.value == category or str(ep.category) == category]
        if version:
            results = [ep for ep in results if ep.api_version == version]
        if group_id:
            group = next((g for g in session.groups if g.group_id == group_id), None)
            if group:
                target_ids = set(group.endpoint_ids)
                results = [ep for ep in results if ep.endpoint_id in target_ids]

        return results

    def get_groups(self, session_id: str) -> List[ApiEndpointGroup]:
        """Retrieve logical groups for a session."""
        session = self._sessions.get(session_id)
        return session.groups if session else []

    def diff_sessions(self, session_id_1: str, session_id_2: str) -> ApiEndpointDiff:
        """Compute differential change between two sessions."""
        s1 = self._sessions.get(session_id_1)
        s2 = self._sessions.get(session_id_2)
        if not s1 or not s2:
            raise KeyError("Both sessions must exist to perform differential analysis.")
        return ApiTemporalDiffTracker.compute_diff(s1, s2)

    def export_session(self, session_id: str, fmt: str = "json") -> str:
        """Export session data in json, jsonl, csv, markdown, html, or openapi format."""
        session = self._sessions.get(session_id)
        if not session:
            raise KeyError(f"Session '{session_id}' not found.")

        fmt = fmt.lower()
        if fmt == "json":
            return session.model_dump_json(indent=2)

        elif fmt == "jsonl":
            lines = [json.dumps({"type": "session", "id": session.session_id, "target": session.target})]
            for ep in session.endpoints:
                lines.append(ep.model_dump_json())
            return "\n".join(lines)

        elif fmt == "csv":
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                "endpoint_id", "canonical_path", "method", "category",
                "style", "api_version", "resource_noun", "resolution_status",
                "auth_required", "validation_status", "parameters_count"
            ])
            for ep in session.endpoints:
                writer.writerow([
                    ep.endpoint_id, ep.canonical_path, ep.http_method, ep.category.value,
                    ep.style.value, ep.api_version or "", ep.resource_noun or "",
                    ep.resolution_status.value, ep.auth_required, ep.validation_status.value,
                    len(ep.parameters)
                ])
            return output.getvalue()

        elif fmt == "markdown":
            lines = [
                f"# ReconX Stage 34 — API Endpoint Intelligence Dossier",
                f"- **Session ID:** `{session.session_id}`",
                f"- **Target:** `{session.target}`",
                f"- **Profile:** `{session.profile}`",
                f"- **Total Endpoints:** {session.total_endpoints}",
                f"- **Unique Paths:** {session.unique_paths}",
                f"- **Total Groups:** {session.total_groups}",
                f"- **Parameters Identified:** {session.total_parameters}",
                "",
                "## API Endpoint Groups",
                "| Group ID | Base URL | Version | Resource Noun | Style | Endpoints | Auth % |",
                "|---|---|---|---|---|---|---|",
            ]
            for g in session.groups:
                lines.append(
                    f"| `{g.group_id}` | `{g.base_url}` | `{g.version_prefix or 'none'}` | `{g.resource_noun}` | {g.style.value} | {g.total_endpoints} | {g.auth_percentage}% |"
                )
            lines.extend([
                "",
                "## Endpoints Inventory",
                "| Method | Canonical Path | Category | Version | Resolution | Auth | Validation |",
                "|---|---|---|---|---|---|---|",
            ])
            for ep in session.endpoints[:100]:  # Cap first 100 in markdown table
                lines.append(
                    f"| **{ep.http_method}** | `{ep.canonical_path}` | {ep.category.value} | `{ep.api_version or '-'}` | {ep.resolution_status.value} | {'Yes' if ep.auth_required else 'No'} | {ep.validation_status.value} |"
                )
            return "\n".join(lines)

        elif fmt == "openapi":
            # Generate OpenAPI 3.0.3 JSON Draft Specification
            paths_dict: Dict[str, Dict[str, Any]] = {}
            for ep in session.endpoints:
                p = ep.canonical_path
                if p not in paths_dict:
                    paths_dict[p] = {}

                method_key = ep.http_method.lower()
                parameters_spec = []
                for param in ep.parameters:
                    parameters_spec.append({
                        "name": param.name,
                        "in": param.location.value,
                        "required": param.required,
                        "schema": {"type": param.data_type},
                        "description": param.description or "",
                    })

                paths_dict[p][method_key] = {
                    "summary": f"{ep.http_method} {ep.canonical_path}",
                    "operationId": f"{method_key}_{ep.endpoint_id}",
                    "tags": [ep.resource_noun or "general"],
                    "parameters": parameters_spec,
                    "responses": {
                        "200": {"description": "Successful operation"},
                    },
                }

            spec = {
                "openapi": "3.0.3",
                "info": {
                    "title": f"ReconX Reconstructed API Specification — {session.target}",
                    "version": "1.0.0",
                    "description": f"Automated technical reconnaissance specification reconstructed by ReconX Stage 34. Session: {session.session_id}",
                },
                "servers": [{"url": session.target if session.target.startswith("http") else f"https://{session.target}"}],
                "paths": paths_dict,
            }
            return json.dumps(spec, indent=2)

        elif fmt == "html":
            return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>ReconX API Intelligence — {session.target}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f172a; color: #f8fafc; margin: 2rem; }}
        h1 {{ color: #38bdf8; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 1rem; background: #1e293b; border-radius: 8px; overflow: hidden; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #334155; }}
        th {{ background: #0f172a; color: #94a3b8; font-weight: 600; }}
        .badge {{ display: inline-block; padding: 3px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: bold; }}
        .get {{ background: #0284c7; color: white; }}
        .post {{ background: #16a34a; color: white; }}
        .put {{ background: #d97706; color: white; }}
        .delete {{ background: #dc2626; color: white; }}
    </style>
</head>
<body>
    <h1>ReconX Stage 34 — API Endpoint Intelligence</h1>
    <p>Target: <strong>{session.target}</strong> | Session: <code>{session.session_id}</code> | Endpoints: <strong>{session.total_endpoints}</strong></p>
    <table>
        <thead>
            <tr><th>Method</th><th>Path</th><th>Category</th><th>Style</th><th>Version</th><th>Parameters</th></tr>
        </thead>
        <tbody>
            {"".join(f"<tr><td><span class='badge {ep.http_method.lower()}'>{ep.http_method}</span></td><td><code>{ep.canonical_path}</code></td><td>{ep.category.value}</td><td>{ep.style.value}</td><td>{ep.api_version or '-'}</td><td>{len(ep.parameters)}</td></tr>" for ep in session.endpoints)}
        </tbody>
    </table>
</body>
</html>"""

        else:
            raise ValueError(f"Unsupported format '{fmt}'. Choose from json, jsonl, csv, markdown, html, openapi.")


api_intel_service = ApiIntelligenceService()
