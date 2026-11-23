"""
ReconX Stage 19 — Service Discovery Planner & Strategy Engine.
Generates explainable service identification plans mapping open ports
to appropriate protocol recognizers, verifying scope, and estimating probe budgets.
"""

from __future__ import annotations

import logging
from typing import Optional

from reconx.core.ports.models import TargetScopeSpec
from reconx.core.services.catalogue import ProtocolCatalogueRegistry
from reconx.core.services.models import ServiceIdentificationPlan
from reconx.core.services.nmap_detector import NmapServiceDetector
from reconx.core.services.normalizer import ServiceScopeValidator

logger = logging.getLogger("reconx.core.services.planner")


class ServiceDiscoveryPlanner:
    """Calculates explainable, resource-bounded service identification plans."""

    @classmethod
    def create_plan(
        cls,
        target: str,
        ports: list[int],
        preferred_tool: str = "auto",
        scope: Optional[TargetScopeSpec] = None,
        max_ports_budget: int = 1000,
    ) -> ServiceIdentificationPlan:
        """
        Generate an explainable service identification plan prior to active network probing.
        """
        warnings: list[str] = []
        scope = scope or TargetScopeSpec()

        # 1. Target scope validation
        norm_tgt = ServiceScopeValidator.validate_target(target, scope=scope)
        if not norm_tgt.is_in_scope:
            return ServiceIdentificationPlan(
                target=target,
                canonical_ip=norm_tgt.canonical_host or "0.0.0.0",
                ports_to_probe=[],
                selected_protocols=[],
                tool_id=preferred_tool,
                estimated_probes=0,
                scope_verified=False,
                warnings=[norm_tgt.scope_violation_reason or "Target is out of authorized scope"],
            )

        canonical_ip = norm_tgt.canonical_host or target

        # 2. Port budget filtering
        clean_ports = sorted(list(set(p for p in ports if 1 <= p <= 65535)))
        if len(clean_ports) > max_ports_budget:
            warnings.append(f"Port list truncated from {len(clean_ports)} to budget {max_ports_budget}")
            clean_ports = clean_ports[:max_ports_budget]

        # 3. Tool resolution
        selected_tool = preferred_tool.lower()
        if selected_tool == "auto":
            # Native prober is always zero-dependency, ultra-fast and preferred for specific ports
            selected_tool = "native_prober"
        elif selected_tool == "nmap" and not NmapServiceDetector.is_available():
            warnings.append("Nmap requested but not installed; falling back to native_prober")
            selected_tool = "native_prober"

        # 4. Map candidate protocols
        detected_protocols: set[str] = set()
        for p in clean_ports:
            protos = ProtocolCatalogueRegistry.get_by_port(p)
            for proto in protos:
                detected_protocols.add(proto.id)

        # Estimate probe budget: 1-2 packets/handshakes per port
        estimated_probes = len(clean_ports) * (2 if selected_tool == "native_prober" else 1)

        return ServiceIdentificationPlan(
            target=target,
            canonical_ip=canonical_ip,
            ports_to_probe=clean_ports,
            selected_protocols=sorted(list(detected_protocols)),
            tool_id=selected_tool,
            estimated_probes=estimated_probes,
            scope_verified=True,
            warnings=warnings,
        )
