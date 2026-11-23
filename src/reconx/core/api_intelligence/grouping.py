"""ReconX Stage 34 — API Endpoint Group Manager.

Clusters canonical endpoints into logical API service boundaries, version prefixes,
and resource controllers with aggregate intelligence metrics.
"""

from __future__ import annotations

import hashlib
from typing import Dict, List, Tuple
from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ApiEndpointGroup,
    ApiStyle,
)


class EndpointGroupManager:
    """Manages logical grouping of API endpoints."""

    @staticmethod
    def group_endpoints(session_id: str, endpoints: List[ApiEndpoint]) -> List[ApiEndpointGroup]:
        """Cluster endpoints by (base_url, version_prefix, resource_noun, style)."""
        groups_dict: Dict[Tuple[str, str, str, str], List[ApiEndpoint]] = {}

        for ep in endpoints:
            base = ep.base_url or "unknown_origin"
            ver = ep.api_version or "unversioned"
            noun = ep.resource_noun or "general"
            style = ep.style.value if isinstance(ep.style, ApiStyle) else str(ep.style)

            key = (base, ver, noun, style)
            if key not in groups_dict:
                groups_dict[key] = []
            groups_dict[key].append(ep)

        result_groups: List[ApiEndpointGroup] = []

        for (base, ver, noun, style), group_eps in groups_dict.items():
            # Generate deterministic group_id
            hash_input = f"{session_id}:{base}:{ver}:{noun}:{style}".encode("utf-8")
            group_id = f"grp_{hashlib.sha256(hash_input).hexdigest()[:12]}"

            # Aggregate methods
            methods_set = set()
            for ep in group_eps:
                methods_set.add(ep.http_method)
                methods_set.update(ep.methods_declared)
                methods_set.update(ep.methods_observed)
            methods_present = sorted(list(methods_set))

            # Aggregate parameters
            param_names = set()
            for ep in group_eps:
                for p in ep.parameters:
                    param_names.add(p.name)

            # Auth percentage
            auth_count = sum(1 for ep in group_eps if ep.auth_required)
            auth_pct = (auth_count / len(group_eps)) * 100.0 if group_eps else 0.0

            endpoint_ids = [ep.endpoint_id for ep in group_eps]

            try:
                style_enum = ApiStyle(style)
            except ValueError:
                style_enum = ApiStyle.RESTFUL

            result_groups.append(
                ApiEndpointGroup(
                    group_id=group_id,
                    session_id=session_id,
                    base_url=base,
                    version_prefix=ver if ver != "unversioned" else None,
                    resource_noun=noun,
                    style=style_enum,
                    total_endpoints=len(group_eps),
                    methods_present=methods_present,
                    parameters_count=len(param_names),
                    auth_percentage=round(auth_pct, 2),
                    endpoint_ids=endpoint_ids,
                )
            )

        # Sort by total endpoints descending
        result_groups.sort(key=lambda g: g.total_endpoints, reverse=True)
        return result_groups
