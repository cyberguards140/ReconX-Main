"""
ReconX Stage 18 — Master Port Discovery & Network Service Enumeration Service.
Coordinates target normalization, scope gating, discovery planning, prober execution,
output normalization, multi-tool correlation, temporal drift tracking, and graph ingestion.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any, Optional

from reconx.core.ports.correlation import PortCorrelationEngine
from reconx.core.ports.history import PortHistoryTracker
from reconx.core.ports.models import (
    HostPortInventory,
    HostState,
    MultiToolComparison,
    PortDiscoveryPlan,
    PortObservation,
    PortPreset,
    PortProtocol,
    PortState,
    PortTransition,
    ScanTechnique,
    TargetScopeSpec,
)
from reconx.core.ports.naabu_prober import NaabuPortProber
from reconx.core.ports.nmap_prober import NmapPortProber
from reconx.core.ports.normalizer import PortScopeValidator
from reconx.core.ports.planner import PortDiscoveryPlanner
from reconx.core.ports.presets import PortPresetRegistry
from reconx.core.ports.prober import NativeSocketProber
from reconx.core.ports.relationships import PortRelationshipBuilder

logger = logging.getLogger("reconx.core.ports.service")


class PortDiscoveryService:
    """Authoritative service coordinating active port discovery across ReconX."""

    def __init__(self):
        self.planner = PortDiscoveryPlanner()
        self.preset_registry = PortPresetRegistry()
        self.history_tracker = PortHistoryTracker()
        self.correlation_engine = PortCorrelationEngine()
        self.relationship_builder = PortRelationshipBuilder()

    def plan_discovery(
        self,
        targets: list[str],
        port_spec: Optional[str] = None,
        protocol: PortProtocol = PortProtocol.TCP,
        preferred_tool: str = "auto",
        budget_max_probes: int = 65535,
        scope: Optional[TargetScopeSpec] = None,
        rate_limit: int = 1000,
        timeout_seconds: float = 2.0,
    ) -> PortDiscoveryPlan:
        """Create an explainable discovery plan with resource and scope boundaries."""
        return self.planner.create_plan(
            targets=targets,
            port_spec=port_spec,
            protocol=protocol,
            preferred_tool=preferred_tool,
            budget_max_probes=budget_max_probes,
            scope=scope,
            rate_limit=rate_limit,
            timeout_seconds=timeout_seconds,
        )

    async def scan_target(
        self,
        target: str,
        port_spec: Optional[str] = "top_100",
        protocol: PortProtocol = PortProtocol.TCP,
        tool: str = "auto",
        scan_technique: Optional[ScanTechnique] = None,
        skip_ping: bool = True,
        timing: str = "-T4",
        concurrency: int = 50,
        timeout_seconds: float = 2.0,
        scope: Optional[TargetScopeSpec] = None,
        execution_id: Optional[str] = None,
    ) -> HostPortInventory:
        """
        Execute port discovery scan against target host, enforcing scope and recording history.
        """
        exec_id = execution_id or str(uuid.uuid4())
        scope = scope or TargetScopeSpec()

        # 1. Scope and target validation
        norm_target = PortScopeValidator.normalize_and_validate_target(target, scope)
        if not norm_target.is_in_scope:
            raise ValueError(
                f"Cannot scan out-of-scope target '{target}': {norm_target.scope_violation_reason}"
            )

        canonical_ip = norm_target.resolved_ips[0] if norm_target.resolved_ips else norm_target.canonical_host
        ports = self.preset_registry.resolve_ports(port_spec or "top_100")

        # 2. Tool resolution
        plan = self.planner.create_plan(
            targets=[target],
            port_spec=port_spec,
            protocol=protocol,
            preferred_tool=tool,
            scope=scope,
        )
        selected_tool = plan.selected_tool

        # Retrieve previous baseline for temporal comparison
        previous_inv = self.history_tracker.get_latest_inventory(target)

        # 3. Execution
        inventory: HostPortInventory
        if selected_tool == "nmap" and NmapPortProber.is_available():
            inventory = await NmapPortProber.scan_target(
                target=norm_target.canonical_host,
                ports=ports,
                protocol=protocol,
                scan_technique=scan_technique or plan.scan_technique,
                skip_ping=skip_ping,
                timing=timing,
                execution_id=exec_id,
            )
        elif selected_tool == "naabu" and NaabuPortProber.is_available():
            inventory = await NaabuPortProber.scan_target(
                target=norm_target.canonical_host,
                ports=ports,
                timeout=timeout_seconds,
                execution_id=exec_id,
            )
        else:
            # Native socket prober
            inventory = await NativeSocketProber.scan_host(
                target=norm_target.canonical_host,
                canonical_ip=canonical_ip,
                ports=ports,
                protocol=protocol,
                concurrency=concurrency,
                timeout=timeout_seconds,
                execution_id=exec_id,
            )

        # Ensure canonical IP is populated
        if not inventory.canonical_ip:
            inventory.canonical_ip = canonical_ip

        # 4. Record in history and calculate drift
        self.history_tracker.record_inventory(inventory)

        return inventory

    async def scan_targets(
        self,
        targets: list[str],
        port_spec: Optional[str] = "top_100",
        protocol: PortProtocol = PortProtocol.TCP,
        tool: str = "auto",
        scope: Optional[TargetScopeSpec] = None,
        concurrency: int = 5,
    ) -> list[HostPortInventory]:
        """Scan multiple targets with bounded concurrency."""
        sem = asyncio.Semaphore(min(max(1, concurrency), 20))
        results: list[HostPortInventory] = []

        async def _scan_one(tgt: str):
            async with sem:
                try:
                    inv = await self.scan_target(
                        target=tgt,
                        port_spec=port_spec,
                        protocol=protocol,
                        tool=tool,
                        scope=scope,
                    )
                    results.append(inv)
                except Exception as e:
                    logger.error(f"Failed scanning target {tgt}: {e}")

        tasks = [_scan_one(t) for t in targets]
        await asyncio.gather(*tasks)
        return results

    async def compare_tools(
        self,
        target: str,
        port_spec: str = "web",
        tools: Optional[list[str]] = None,
        scope: Optional[TargetScopeSpec] = None,
    ) -> list[MultiToolComparison]:
        """
        Execute scan with multiple tools against target and correlate results.
        """
        tools_to_run = tools or ["native", "nmap"]
        all_obs: list[PortObservation] = []

        for t_name in tools_to_run:
            try:
                inv = await self.scan_target(
                    target=target,
                    port_spec=port_spec,
                    tool=t_name,
                    scope=scope,
                )
                all_obs.extend(inv.ports)
            except Exception as e:
                logger.warning(f"Tool {t_name} failed during comparison scan: {e}")

        return self.correlation_engine.correlate_observations(all_obs)

    def get_inventory(self, target: str) -> Optional[HostPortInventory]:
        """Retrieve most recent recorded inventory for target."""
        return self.history_tracker.get_latest_inventory(target)

    def get_history(self, target: str) -> list[PortTransition]:
        """Compute state transitions across recorded inventories for target."""
        snaps = self.history_tracker._INVENTORY_STORE.get(target.lower(), [])
        if not snaps:
            return []
        if len(snaps) == 1:
            return self.history_tracker.compute_transitions(snaps[0], None)
        return self.history_tracker.compute_transitions(snaps[-1], snaps[-2])

    def list_presets(self) -> list[PortPreset]:
        """List all available curated port presets."""
        return self.preset_registry.list_presets()

    def list_tools(self) -> list[dict[str, Any]]:
        """List status of all supported network port discovery tools."""
        return [
            {
                "tool_id": "nmap",
                "name": "Nmap Port Scanner",
                "is_installed": NmapPortProber.is_available(),
                "version": NmapPortProber.get_version(),
                "is_privileged": NmapPortProber.is_privileged(),
                "supported_protocols": ["tcp", "udp"],
                "default_technique": "tcp_syn" if NmapPortProber.is_privileged() else "tcp_connect",
            },
            {
                "tool_id": "naabu",
                "name": "ProjectDiscovery Naabu",
                "is_installed": NaabuPortProber.is_available(),
                "version": NaabuPortProber.get_version(),
                "is_privileged": False,
                "supported_protocols": ["tcp"],
                "default_technique": "tcp_syn",
            },
            {
                "tool_id": "native_socket",
                "name": "ReconX Native Async Prober",
                "is_installed": True,
                "version": "3.12",
                "is_privileged": False,
                "supported_protocols": ["tcp", "udp"],
                "default_technique": "native_socket",
            },
        ]


# Global singleton instance
port_discovery_service = PortDiscoveryService()
