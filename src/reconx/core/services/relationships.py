"""
ReconX Stage 19 — Service Intelligence Graph & Relationship Subsystem.
Integrates identified services and protocols into the Stage 7 unified attack surface graph,
generating deterministic asset IDs, semantic relationships, and provenance edges.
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
from reconx.core.services.models import (
    HostServiceDossier,
    ServiceObservation,
    ServiceState,
)

logger = logging.getLogger("reconx.core.services.relationships")


class ServiceRelationshipBuilder:
    """Builds canonical asset records and relationship edges for identified services."""

    @classmethod
    def build_service_canonical_id(cls, ip: str, port: int, transport: str) -> str:
        """Deterministic canonical asset ID for a service: service:{ip}:{port}/{transport}."""
        return f"service:{ip}:{port}/{transport.lower()}"

    @classmethod
    def build_port_canonical_id(cls, ip: str, port: int, transport: str) -> str:
        """Deterministic canonical asset ID for a port: port:{ip}:{port}/{transport}."""
        return f"port:{ip}:{port}/{transport.lower()}"

    @classmethod
    def build_host_canonical_id(cls, host_or_ip: str) -> tuple[str, AssetType]:
        """Generate canonical ID and AssetType for host."""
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
        dossier: HostServiceDossier,
        project_id: str = "default",
    ) -> dict[str, Any]:
        """
        Transform a HostServiceDossier into canonical graph nodes, edges, and observations.
        """
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []
        observations: list[dict[str, Any]] = []

        host_id, host_type = cls.build_host_canonical_id(dossier.canonical_ip or dossier.target)
        nodes.append({
            "id": host_id,
            "type": host_type.value,
            "canonical_name": dossier.target,
            "metadata": {
                "ip": dossier.canonical_ip,
                "services_count": dossier.identified_count,
            },
        })

        for srv in dossier.services:
            srv_id = cls.build_service_canonical_id(srv.canonical_ip, srv.port, srv.transport)
            port_id = cls.build_port_canonical_id(srv.canonical_ip, srv.port, srv.transport)

            # Service node
            nodes.append({
                "id": srv_id,
                "type": "service",
                "canonical_name": f"{srv.service_name} on {srv.canonical_ip}:{srv.port}",
                "metadata": {
                    "protocol": srv.protocol,
                    "service_name": srv.service_name,
                    "product": srv.product,
                    "vendor": srv.vendor,
                    "version_hint": srv.version_hint,
                    "banner": srv.banner,
                    "state": srv.state.value,
                    "confidence": srv.confidence.value,
                    "tls_observed": srv.tls_observed,
                    "tool_id": srv.tool_id,
                },
            })

            # Edge 1: HOST_EXPOSES_PORT / HOST -> PORT
            edges.append({
                "source": host_id,
                "target": port_id,
                "type": "HOST_EXPOSES_PORT",
                "metadata": {"port": srv.port, "transport": srv.transport},
            })

            # Edge 2: PORT_SERVES_SERVICE / PORT -> SERVICE
            edges.append({
                "source": port_id,
                "target": srv_id,
                "type": "PORT_SERVES_SERVICE",
                "metadata": {"protocol": srv.protocol},
            })

            # Edge 3: SERVICE_USES_PROTOCOL / SERVICE -> PROTOCOL
            proto_node_id = f"protocol:{srv.protocol}"
            nodes.append({
                "id": proto_node_id,
                "type": "protocol",
                "canonical_name": srv.protocol.upper(),
                "metadata": {},
            })
            edges.append({
                "source": srv_id,
                "target": proto_node_id,
                "type": "SERVICE_USES_PROTOCOL",
                "metadata": {},
            })

            # Edge 4: TLS Association
            if srv.tls_observed:
                tls_id = f"tls:{srv.canonical_ip}:{srv.port}"
                nodes.append({
                    "id": tls_id,
                    "type": "tls_endpoint",
                    "canonical_name": f"TLS on {srv.canonical_ip}:{srv.port}",
                    "metadata": {
                        "tls_version": srv.tls_version,
                        "alpn": srv.alpn_selected,
                        "cert_fingerprint": srv.cert_fingerprint,
                    },
                })
                edges.append({
                    "source": srv_id,
                    "target": tls_id,
                    "type": "SERVICE_USES_TLS",
                    "metadata": {},
                })

            # Add observation
            observations.append({
                "asset_id": srv_id,
                "source": srv.tool_id,
                "observation_type": "SERVICE_IDENTIFICATION",
                "value": {
                    "protocol": srv.protocol,
                    "service_name": srv.service_name,
                    "state": srv.state.value,
                    "confidence_score": srv.confidence_score,
                },
                "confidence": srv.confidence.value,
                "observed_at": srv.observed_at.isoformat(),
            })

        return {
            "nodes": nodes,
            "edges": edges,
            "observations": observations,
        }
