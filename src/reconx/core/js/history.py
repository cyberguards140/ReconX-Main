"""ReconX Stage 26 — Historical JavaScript Intelligence Comparison Engine.

Compares client-side intelligence across sweeps, detecting newly introduced bundles,
drift in API endpoints, modified SPA routes, and frontend framework migrations.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Set

from reconx.core.js.models import (
    ClientSideRoute,
    ExtractedEndpoint,
    FrameworkObservation,
    JavaScriptAsset,
    JsHistoricalDiff,
)

logger = logging.getLogger("reconx.core.js.history")


class JsHistoryEngine:
    """Computes differential deltas across historical JavaScript intelligence sessions."""

    @classmethod
    def compare_sessions(
        cls,
        session_a_id: str,
        session_b_id: str,
        target: str,
        scripts_a: List[JavaScriptAsset],
        scripts_b: List[JavaScriptAsset],
        endpoints_a: List[ExtractedEndpoint],
        endpoints_b: List[ExtractedEndpoint],
        routes_a: List[ClientSideRoute],
        routes_b: List[ClientSideRoute],
        frameworks_a: List[FrameworkObservation],
        frameworks_b: List[FrameworkObservation],
    ) -> JsHistoricalDiff:
        """Compare baseline session A against subsequent session B.
        
        Args:
            session_a_id: Baseline session ID.
            session_b_id: Current session ID.
            target: Target domain or origin.
            scripts_a, scripts_b: Discovered scripts in runs A and B.
            endpoints_a, endpoints_b: Extracted endpoints in runs A and B.
            routes_a, routes_b: Client routes in runs A and B.
            frameworks_a, frameworks_b: Frameworks in runs A and B.
            
        Returns:
            JsHistoricalDiff delta model.
        """
        urls_a = {s.normalized_url for s in scripts_a}
        urls_b = {s.normalized_url for s in scripts_b}

        new_scripts = sorted(list(urls_b - urls_a))
        removed_scripts = sorted(list(urls_a - urls_b))

        ep_a = {e.normalized_url for e in endpoints_a}
        ep_b = {e.normalized_url for e in endpoints_b}

        new_endpoints = sorted(list(ep_b - ep_a))
        removed_endpoints = sorted(list(ep_a - ep_b))

        rt_a = {r.path_pattern for r in routes_a}
        rt_b = {r.path_pattern for r in routes_b}

        new_routes = sorted(list(rt_b - rt_a))
        removed_routes = sorted(list(rt_a - rt_b))

        fw_a = {f.framework.value for f in frameworks_a}
        fw_b = {f.framework.value for f in frameworks_b}

        changed_frameworks = sorted(list(fw_a ^ fw_b))

        return JsHistoricalDiff(
            session_a_id=session_a_id,
            session_b_id=session_b_id,
            target=target,
            new_scripts=new_scripts,
            removed_scripts=removed_scripts,
            new_endpoints=new_endpoints,
            removed_endpoints=removed_endpoints,
            new_routes=new_routes,
            removed_routes=removed_routes,
            changed_frameworks=changed_frameworks,
        )
