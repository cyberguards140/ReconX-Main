"""
ReconX Stage 18 — Explainable Discovery Planner & Strategy Engine.
Selects optimal discovery tools, resolves port presets, validates multi-stage
scope boundaries, and calculates packet/probe resource budgets.
"""

from __future__ import annotations

import logging
from typing import Optional

from reconx.core.ports.models import (
    NormalizedTarget,
    PortDiscoveryPlan,
    PortProtocol,
    ScanTechnique,
    TargetScopeSpec,
)
from reconx.core.ports.naabu_prober import NaabuPortProber
from reconx.core.ports.nmap_prober import NmapPortProber
from reconx.core.ports.normalizer import PortScopeValidator
from reconx.core.ports.presets import PortPresetRegistry

logger = logging.getLogger("reconx.core.ports.planner")


class PortDiscoveryPlanner:
    """Calculates explainable, resource-bounded port discovery execution plans."""

    @classmethod
    def create_plan(
        cls,
        targets: list[str],
        port_spec: Optional[str] = None,
        protocol: PortProtocol = PortProtocol.TCP,
        preferred_tool: str = "auto",
        budget_max_probes: int = 65535,
        scope: Optional[TargetScopeSpec] = None,
        rate_limit: int = 1000,
        timeout_seconds: float = 2.0,
    ) -> PortDiscoveryPlan:
        """
        Generate a validated, explainable execution plan prior to active network probing.
        """
        warnings: list[str] = []
        normalized_targets: list[NormalizedTarget] = []
        scope = scope or TargetScopeSpec()

        # 1. Target scope validation
        for tgt in targets:
            norm_tgt = PortScopeValidator.normalize_and_validate_target(tgt, scope)
            normalized_targets.append(norm_tgt)
            if not norm_tgt.is_in_scope:
                warnings.append(
                    f"Target '{tgt}' is OUT OF SCOPE: {norm_tgt.scope_violation_reason}"
                )

        # 2. Port resolution
        effective_ports = PortPresetRegistry.resolve_ports(port_spec or "top_100")
        if not effective_ports:
            warnings.append("No valid ports specified; falling back to top_100")
            effective_ports = PortPresetRegistry.resolve_ports("top_100")

        # 3. Probe budget calculation
        valid_targets_count = sum(1 for nt in normalized_targets if nt.is_in_scope)
        estimated_probes = valid_targets_count * len(effective_ports)

        if estimated_probes > budget_max_probes:
            warnings.append(
                f"Estimated probe volume ({estimated_probes}) exceeds budget ({budget_max_probes}). "
                "Active probing requires explicit resource expansion."
            )

        # 4. Tool selection and technique resolution
        selected_tool = preferred_tool.lower()
        fallback_tool = None
        fallback_reason = None
        scan_tech = ScanTechnique.TCP_CONNECT

        has_nmap = NmapPortProber.is_available()
        has_naabu = NaabuPortProber.is_available()
        is_root = NmapPortProber.is_privileged()

        if protocol == PortProtocol.UDP:
            scan_tech = ScanTechnique.UDP_PROBE
            if selected_tool in ("auto", "nmap"):
                if has_nmap:
                    selected_tool = "nmap"
                else:
                    selected_tool = "native_socket"
                    fallback_tool = "native_socket"
                    fallback_reason = "Nmap binary missing for UDP scan; falling back to NativeSocketProber."
            elif selected_tool == "native":
                selected_tool = "native_socket"
        else:
            # TCP Discovery
            if selected_tool == "auto":
                if has_nmap:
                    selected_tool = "nmap"
                    scan_tech = ScanTechnique.TCP_SYN if is_root else ScanTechnique.TCP_CONNECT
                    if not is_root:
                        warnings.append("Non-root environment: Nmap running in unprivileged TCP Connect mode (-sT).")
                elif has_naabu:
                    selected_tool = "naabu"
                    scan_tech = ScanTechnique.TCP_SYN
                else:
                    selected_tool = "native_socket"
                    scan_tech = ScanTechnique.NATIVE_SOCKET
                    warnings.append("External scanners (Nmap/Naabu) missing; utilizing NativeSocketProber.")
            elif selected_tool == "nmap":
                if not has_nmap:
                    selected_tool = "native_socket"
                    fallback_tool = "native_socket"
                    fallback_reason = "Requested Nmap is not installed on host. Falling back to NativeSocketProber."
                else:
                    scan_tech = ScanTechnique.TCP_SYN if is_root else ScanTechnique.TCP_CONNECT
            elif selected_tool == "naabu":
                if not has_naabu:
                    if has_nmap:
                        selected_tool = "nmap"
                        fallback_tool = "nmap"
                        fallback_reason = "Requested Naabu is not installed on host. Falling back to Nmap."
                        scan_tech = ScanTechnique.TCP_SYN if is_root else ScanTechnique.TCP_CONNECT
                    else:
                        selected_tool = "native_socket"
                        fallback_tool = "native_socket"
                        fallback_reason = "Requested Naabu is not installed on host. Falling back to NativeSocketProber."
                        scan_tech = ScanTechnique.NATIVE_SOCKET
            elif selected_tool in ("native", "native_socket"):
                selected_tool = "native_socket"
                scan_tech = ScanTechnique.NATIVE_SOCKET

        return PortDiscoveryPlan(
            targets=targets,
            normalized_targets=normalized_targets,
            port_spec=port_spec or "top_100",
            effective_ports=effective_ports,
            protocol=protocol,
            selected_tool=selected_tool,
            fallback_tool=fallback_tool,
            fallback_reason=fallback_reason,
            scan_technique=scan_tech,
            estimated_probes=estimated_probes,
            rate_limit=rate_limit,
            timeout_seconds=timeout_seconds,
            scope_verified=all(nt.is_in_scope for nt in normalized_targets),
            warnings=warnings,
        )
