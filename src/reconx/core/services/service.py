"""
ReconX Stage 19 — Master Service Identification & Protocol Recognition Service.
Coordinates target normalization, scope gating, discovery planning, protocol-specific probers,
external detector adapters (Nmap -sV, ZGrab2), multi-source correlation, and temporal drift tracking.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any, Optional

from reconx.core.ports.models import TargetScopeSpec
from reconx.core.ports.service import PortDiscoveryService
from reconx.core.services.catalogue import ProtocolCatalogueRegistry
from reconx.core.services.correlation import ServiceCorrelator
from reconx.core.services.history import ServiceHistoryTracker
from reconx.core.services.models import (
    HostServiceDossier,
    MultiSourceServiceComparison,
    ProtocolEntry,
    RecognitionMethod,
    ServiceIdentificationPlan,
    ServiceObservation,
    ServiceState,
    ServiceTransition,
)
from reconx.core.services.nmap_detector import NmapServiceDetector
from reconx.core.services.normalizer import ServiceNormalizer, ServiceScopeValidator
from reconx.core.services.planner import ServiceDiscoveryPlanner
from reconx.core.services.recognizers import NativeServiceProber
from reconx.core.services.relationships import ServiceRelationshipBuilder
from reconx.core.services.zgrab_detector import ZGrabServiceDetector

logger = logging.getLogger("reconx.core.services.service")


class ServiceIdentificationService:
    """Authoritative service coordinating active protocol and service identification in ReconX."""

    def __init__(self):
        self.planner = ServiceDiscoveryPlanner()
        self.catalogue = ProtocolCatalogueRegistry()
        self.correlator = ServiceCorrelator()
        self.history_tracker = ServiceHistoryTracker()
        self.relationship_builder = ServiceRelationshipBuilder()

    def plan_identification(
        self,
        target: str,
        ports: list[int],
        preferred_tool: str = "auto",
        scope: Optional[TargetScopeSpec] = None,
        max_ports_budget: int = 1000,
    ) -> ServiceIdentificationPlan:
        """Create an explainable service identification plan prior to active network probing."""
        return self.planner.create_plan(
            target=target,
            ports=ports,
            preferred_tool=preferred_tool,
            scope=scope,
            max_ports_budget=max_ports_budget,
        )

    async def identify_service(
        self,
        target: str,
        port: int,
        transport: str = "tcp",
        protocol: Optional[str] = None,
        tool: str = "native_prober",
        scope: Optional[TargetScopeSpec] = None,
        timeout: float = 3.0,
        sni: Optional[str] = None,
        execution_id: Optional[str] = None,
    ) -> ServiceObservation:
        """
        Identify network service and protocol on a single port.
        A port number alone is never treated as proof of a service.
        """
        scope = scope or TargetScopeSpec()
        norm_tgt = ServiceScopeValidator.validate_target(target, scope=scope)
        if not norm_tgt.is_in_scope:
            raise PermissionError(norm_tgt.scope_violation_reason or "Target is outside authorized scope")

        canonical_ip = norm_tgt.canonical_host or target
        exec_id = execution_id or f"srv-{uuid.uuid4().hex[:8]}"

        selected_tool = tool.lower()
        if selected_tool in ("nmap", "nmap_service"):
            if not NmapServiceDetector.is_available():
                logger.warning("Nmap is not installed; falling back to native_prober")
                selected_tool = "native_prober"
            else:
                observations = await NmapServiceDetector.detect_services(
                    target=target,
                    canonical_ip=canonical_ip,
                    ports=[port],
                    transport=transport,
                    timeout=timeout * 3.0,
                    execution_id=exec_id,
                )
                if observations:
                    return observations[0]

        if selected_tool == "zgrab2":
            if ZGrabServiceDetector.is_available():
                observations = await ZGrabServiceDetector.detect_services(
                    target=target,
                    canonical_ip=canonical_ip,
                    ports=[port],
                    transport=transport,
                    protocol=protocol or "http",
                    timeout=timeout,
                    execution_id=exec_id,
                )
                if observations:
                    return observations[0]
            selected_tool = "native_prober"

        # Default: Native pure-Python asynchronous probers
        return await NativeServiceProber.probe_service(
            host=target,
            canonical_ip=canonical_ip,
            port=port,
            transport=transport,
            protocol_hint=protocol,
            timeout=timeout,
            execution_id=exec_id,
            sni=sni,
        )

    async def identify_host_services(
        self,
        target: str,
        ports: Optional[list[int]] = None,
        tool: str = "native_prober",
        scope: Optional[TargetScopeSpec] = None,
        concurrency: int = 5,
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
    ) -> HostServiceDossier:
        """
        Identify services operating across multiple ports on a target host.
        If ports is None, retrieves previously discovered open ports from Stage 18 inventory.
        """
        scope = scope or TargetScopeSpec()
        norm_tgt = ServiceScopeValidator.validate_target(target, scope=scope)
        if not norm_tgt.is_in_scope:
            raise PermissionError(norm_tgt.scope_violation_reason or "Target is outside authorized scope")

        canonical_ip = norm_tgt.canonical_host or target
        exec_id = execution_id or f"host-srv-{uuid.uuid4().hex[:8]}"
        start_time = time.perf_counter()

        # 1. Resolve ports to probe
        ports_to_probe: list[int] = []
        if ports is not None:
            ports_to_probe = [p for p in ports if 1 <= p <= 65535]
        else:
            # Query Stage 18 port inventory
            port_svc = PortDiscoveryService()
            inv = port_svc.get_inventory(target)
            if inv:
                ports_to_probe = inv.open_ports
            else:
                # Default minimal reconnaissance ports if no inventory exists
                ports_to_probe = [80, 443, 22]

        if not ports_to_probe:
            return HostServiceDossier(
                target=target,
                canonical_ip=canonical_ip,
                total_services_checked=0,
                identified_count=0,
                probable_count=0,
                unknown_count=0,
                services=[],
                duration_seconds=0.0,
                tool_id=tool,
                execution_id=exec_id,
            )

        selected_tool = tool.lower()
        observations: list[ServiceObservation] = []

        # 2. Bulk detection with Nmap if selected and available
        if selected_tool in ("nmap", "nmap_service") and NmapServiceDetector.is_available():
            observations = await NmapServiceDetector.detect_services(
                target=target,
                canonical_ip=canonical_ip,
                ports=ports_to_probe,
                timeout=timeout * len(ports_to_probe),
                execution_id=exec_id,
            )
        else:
            # 3. Native bounded concurrency probing
            sem = asyncio.Semaphore(min(max(1, concurrency), 20))

            async def _probe_one(p: int):
                async with sem:
                    try:
                        obs = await NativeServiceProber.probe_service(
                            host=target,
                            canonical_ip=canonical_ip,
                            port=p,
                            transport="tcp",
                            timeout=timeout,
                            execution_id=exec_id,
                        )
                        observations.append(obs)
                    except Exception as exc:
                        logger.debug(f"Service probe failed on {target}:{p}: {exc}")

            tasks = [_probe_one(p) for p in ports_to_probe]
            await asyncio.gather(*tasks)

        elapsed = time.perf_counter() - start_time

        # 4. Build host dossier
        dossier = ServiceNormalizer.build_dossier(
            target=target,
            canonical_ip=canonical_ip,
            observations=observations,
            duration_seconds=elapsed,
            tool_id=tool,
            execution_id=exec_id,
        )

        # 5. Persist to historical store
        self.history_tracker.record_dossier(dossier)

        return dossier

    async def from_port_inventory(
        self,
        target: str,
        tool: str = "native_prober",
        scope: Optional[TargetScopeSpec] = None,
        concurrency: int = 5,
    ) -> HostServiceDossier:
        """Convenience method identifying services on all open ports from Stage 18 inventory."""
        return await self.identify_host_services(
            target=target,
            ports=None,  # Automatically retrieves from Stage 18 inventory
            tool=tool,
            scope=scope,
            concurrency=concurrency,
        )

    async def compare_sources(
        self,
        target: str,
        port: int,
        transport: str = "tcp",
        tools: Optional[list[str]] = None,
        scope: Optional[TargetScopeSpec] = None,
    ) -> MultiSourceServiceComparison:
        """
        Probe service using multiple detection tools and compute consensus.
        """
        tools_to_run = tools or ["native_prober", "nmap"]
        observations: list[ServiceObservation] = []

        for t in tools_to_run:
            try:
                obs = await self.identify_service(
                    target=target,
                    port=port,
                    transport=transport,
                    tool=t,
                    scope=scope,
                )
                observations.append(obs)
            except Exception as e:
                logger.warning(f"Tool {t} failed during service comparison: {e}")

        return self.correlator.correlate_port(
            target=target,
            port=port,
            transport=transport,
            observations=observations,
        )

    def get_history(self, target: str) -> list[ServiceTransition]:
        """Compute service drift transitions across recorded dossiers for target."""
        dossiers = self.history_tracker._DOSSIER_STORE.get(target.lower(), [])
        if not dossiers:
            return []
        if len(dossiers) == 1:
            return self.history_tracker.detect_transitions([], dossiers[0].services)
        return self.history_tracker.detect_transitions(dossiers[-2].services, dossiers[-1].services)

    def list_protocols(self, category: Optional[str] = None) -> list[ProtocolEntry]:
        """List all 32 catalogued protocols, optionally filtered by family category."""
        all_protos = self.catalogue.list_all()
        if category:
            cat_low = category.lower().strip()
            return [p for p in all_protos if p.category == cat_low]
        return all_protos

    def list_tools(self) -> list[dict[str, Any]]:
        """List capabilities and installation status of supported service detectors."""
        return [
            {
                "tool_id": "native_prober",
                "name": "ReconX Native Protocol Prober",
                "is_installed": True,
                "version": "1.0.0",
                "supported_protocols": [p.id for p in self.catalogue.list_all()],
                "description": "Zero-dependency pure Python async probers with zero credentials and non-destructive handshakes.",
            },
            {
                "tool_id": "nmap",
                "name": "Nmap Service Version Scanner (-sV)",
                "is_installed": NmapServiceDetector.is_available(),
                "version": NmapServiceDetector.get_version(),
                "is_privileged": NmapServiceDetector.is_privileged(),
                "supported_protocols": ["tcp", "udp"],
                "description": "Comprehensive banner and service version engine using Nmap -sV with configurable intensity.",
            },
            {
                "tool_id": "zgrab2",
                "name": "ZGrab2 Application Handshake Scanner",
                "is_installed": ZGrabServiceDetector.is_available(),
                "version": ZGrabServiceDetector.get_version(),
                "supported_protocols": ["http", "tls", "ssh"],
                "description": "Modular application layer prober (gracefully bypassed when uninstalled).",
            },
        ]


service_identification_service = ServiceIdentificationService()

