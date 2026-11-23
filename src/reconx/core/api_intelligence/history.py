"""ReconX Stage 34 — API Temporal Diff and Change Tracker.

Compares API endpoint sessions across time, identifying additions, deprecations,
method variations, new parameters, and version transitions.
"""

from __future__ import annotations

from typing import Dict, List, Set
from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ApiEndpointDiff,
    ApiIntelligenceSession,
)


class ApiTemporalDiffTracker:
    """Computes differential analysis between API intelligence sessions."""

    @staticmethod
    def compute_diff(session_1: ApiIntelligenceSession, session_2: ApiIntelligenceSession) -> ApiEndpointDiff:
        """Compute structural delta between session_1 (baseline) and session_2 (current)."""
        eps_1_map: Dict[str, ApiEndpoint] = {ep.canonical_path: ep for ep in session_1.endpoints}
        eps_2_map: Dict[str, ApiEndpoint] = {ep.canonical_path: ep for ep in session_2.endpoints}

        paths_1 = set(eps_1_map.keys())
        paths_2 = set(eps_2_map.keys())

        new_paths = sorted(list(paths_2 - paths_1))
        removed_paths = sorted(list(paths_1 - paths_2))
        common_paths = paths_1 & paths_2

        modified_methods: Dict[str, Dict[str, List[str]]] = {}
        new_params: Dict[str, List[str]] = {}
        version_changes: Dict[str, str] = {}

        for p in common_paths:
            ep1 = eps_1_map[p]
            ep2 = eps_2_map[p]

            # Method changes
            m1 = set(ep1.methods_declared + ep1.methods_observed + [ep1.http_method])
            m2 = set(ep2.methods_declared + ep2.methods_observed + [ep2.http_method])
            if m1 != m2:
                modified_methods[p] = {
                    "previous": sorted(list(m1)),
                    "current": sorted(list(m2)),
                }

            # Parameter changes
            p1_names = set(param.name for param in ep1.parameters)
            p2_names = set(param.name for param in ep2.parameters)
            added_p = p2_names - p1_names
            if added_p:
                new_params[p] = sorted(list(added_p))

            # Version changes
            if ep1.api_version != ep2.api_version:
                version_changes[p] = f"{ep1.api_version} -> {ep2.api_version}"

        return ApiEndpointDiff(
            session_id_1=session_1.session_id,
            session_id_2=session_2.session_id,
            new_endpoints=new_paths,
            removed_endpoints=removed_paths,
            modified_methods=modified_methods,
            new_parameters=new_params,
            version_changes=version_changes,
        )
