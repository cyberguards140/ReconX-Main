"""
ReconX Stage 20 — Service Version Detection Planner.
Generates explainable pre-probe plans, verifies scope boundaries,
maps endpoints to candidate collectors, and bounds resource budgets.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from reconx.core.ports.models import TargetScopeSpec
from reconx.core.services.normalizer import ServiceScopeValidator
from reconx.core.versions.models import VersionDetectionPlan
from reconx.core.versions.nmap_adapter import NmapVersionAdapter

logger = logging.getLogger("reconx.core.versions.planner")


class VersionDetectionPlanner:
    """Calculates explainable, resource-bounded version intelligence plans."""

    @classmethod
    def create_plan(
        cls,
        target: str,
        endpoints: list[dict[str, Any]],
        preferred_tool: str = "auto",
        scope: Optional[TargetScopeSpec] = None,
        max_endpoints_budget: int = 500,
    ) -> VersionDetectionPlan:
        """
        Generate an explainable version detection plan prior to active network probing.
        """
        warnings: list[str] = []
        scope = scope or TargetScopeSpec()

        # 1. Target scope validation
        norm_tgt = ServiceScopeValidator.validate_target(target, scope=scope)
        if not norm_tgt.is_in_scope:
            return VersionDetectionPlan(
                target=target,
                canonical_ip=norm_tgt.canonical_host or "0.0.0.0",
                endpoints_to_probe=[],
                tool_id=preferred_tool,
                estimated_exchanges=0,
                scope_verified=False,
                warnings=[norm_tgt.scope_violation_reason or "Target is outside authorized scope"],
            )

        canonical_ip = norm_tgt.canonical_host or target

        # 2. Endpoint budget filtering
        clean_endpoints: list[dict[str, Any]] = []
        for ep in endpoints:
            port = int(ep.get("port", 0))
            if 1 <= port <= 65535:
                clean_endpoints.append({
                    "port": port,
                    "transport": ep.get("transport", "tcp").lower(),
                    "protocol": ep.get("protocol", "unknown").lower(),
                })

        if len(clean_endpoints) > max_endpoints_budget:
            warnings.append(f"Endpoints truncated from {len(clean_endpoints)} to budget {max_endpoints_budget}")
            clean_endpoints = clean_endpoints[:max_endpoints_budget]

        # 3. Tool selection
        selected_tool = preferred_tool.lower()
        if selected_tool == "auto":
            selected_tool = "native"
        elif selected_tool in ("nmap", "nmap_sv") and not NmapVersionAdapter.is_available():
            warnings.append("Nmap requested but not installed; falling back to native engine")
            selected_tool = "native"

        # 4. Estimated exchanges: bounded 1-2 handshakes per endpoint
        estimated_exchanges = len(clean_endpoints) * 2

        return VersionDetectionPlan(
            target=target,
            canonical_ip=canonical_ip,
            endpoints_to_probe=clean_endpoints,
            tool_id=selected_tool,
            estimated_exchanges=estimated_exchanges,
            scope_verified=True,
            warnings=warnings,
        )
