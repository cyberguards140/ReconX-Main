"""
ReconX Stage 18 — Port Intelligence Graph & Relationship Subsystem.
Integrates port discovery findings into the Stage 7 unified attack surface graph,
generating canonical asset IDs, semantic relationships, and provenance edges.
"""

from __future__ import annotations

import logging
from typing import Any

from reconx.core.intelligence.enums import (
    AssetType,
    ConfidenceLevel,
    ObservationType,
    RelationshipType,
)
from reconx.core.ports.models import (
    HostPortInventory,
    PortObservation,
    PortProtocol,
    PortState,
)

logger = logging.getLogger("reconx.core.ports.relationships")


class PortRelationshipBuilder:
    """Builds canonical asset records and relationship edges for discovered ports."""

    @classmethod
    def build_port_canonical_id(cls, ip: str, port: int, protocol: PortProtocol) -> str:
        """Generate deterministic canonical asset ID for a network port."""
        return f"port:{ip}:{port}/{protocol.value}"

    @classmethod
    def build_host_canonical_id(cls, host_or_ip: str) -> tuple[str, AssetType]:
        """Generate canonical ID and AssetType for a host target."""
        clean = host_or_ip.strip()
        if ":" in clean:
            return f"ipv6:{clean}", AssetType.IPV6
        import re
        if re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", clean):
            return f"ipv4:{clean}", AssetType.IPV4
        return f"domain:{clean.lower()}", AssetType.DOMAIN

    @classmethod
    def build_graph_elements(
        cls,
        inventory: HostPortInventory,
        project_id: str = "default",
    ) -> dict[str, Any]:
        """
        Transform a HostPortInventory into canonical nodes, edges, and observations
        compliant with Stage 7 unified intelligence specifications.
        """
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []
        observations: list[dict[str, Any]] = []

        host_id, host_type = cls.build_host_canonical_id(inventory.target)
        nodes.append({
            "id": host_id,
            "asset_type": host_type.value,
            "value": inventory.target,
            "project_id": project_id,
        })

        # If hostname resolved to IP, add IP node and RESOLVES_TO edge
        if inventory.canonical_ip and inventory.canonical_ip != inventory.target:
            ip_id, ip_type = cls.build_host_canonical_id(inventory.canonical_ip)
            nodes.append({
                "id": ip_id,
                "asset_type": ip_type.value,
                "value": inventory.canonical_ip,
                "project_id": project_id,
            })
            edges.append({
                "source_id": host_id,
                "target_id": ip_id,
                "relationship_type": RelationshipType.RESOLVES_TO.value,
                "confidence": 1.0,
            })

        # Process each observed port
        for obs in inventory.ports:
            # We register asset node for open and filtered ports
            port_id = cls.build_port_canonical_id(obs.canonical_ip, obs.port, obs.protocol)

            nodes.append({
                "id": port_id,
                "asset_type": AssetType.PORT.value,
                "value": f"{obs.canonical_ip}:{obs.port}/{obs.protocol.value}",
                "project_id": project_id,
                "attributes": {
                    "port": obs.port,
                    "protocol": obs.protocol.value,
                    "state": obs.state.value,
                    "service_hint": obs.service_hint,
                },
            })

            # Edge: Host / IP EXPOSES Port
            source_node_id = host_id if inventory.target != inventory.canonical_ip else f"ipv4:{obs.canonical_ip}"
            edges.append({
                "source_id": source_node_id,
                "target_id": port_id,
                "relationship_type": RelationshipType.EXPOSES.value,
                "confidence": obs.confidence,
                "attributes": {
                    "state": obs.state.value,
                    "tool": obs.tool_id,
                    "technique": obs.scan_technique.value,
                },
            })

            # Unified observation
            observations.append({
                "asset_id": port_id,
                "canonical_id": port_id,
                "observation_type": ObservationType.PORT_OPEN.value if obs.state == PortState.OPEN else "service.port_observed",
                "observed_value": f"{obs.port}/{obs.protocol.value}:{obs.state.value}",
                "attributes": {
                    "port": obs.port,
                    "protocol": obs.protocol.value,
                    "state": obs.state.value,
                    "original_state": obs.original_state,
                    "reason": obs.reason,
                    "service_hint": obs.service_hint,
                    "banner": obs.banner,
                    "rtt_ms": obs.rtt_ms,
                    "tool_id": obs.tool_id,
                    "scan_technique": obs.scan_technique.value,
                },
                "source_tool_id": obs.tool_id,
                "confidence": ConfidenceLevel.CONFIRMED.value if obs.state == PortState.OPEN else ConfidenceLevel.HIGH.value,
                "confidence_score": obs.confidence,
                "execution_id": obs.execution_id,
                "observed_at": obs.observed_at.isoformat(),
            })

        return {
            "target": inventory.target,
            "nodes": nodes,
            "edges": edges,
            "observations": observations,
        }
