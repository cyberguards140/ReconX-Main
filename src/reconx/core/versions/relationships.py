"""
ReconX Stage 20 — Service Version Attack Surface Graph Integration.
Translates version and product observations into Stage 7 Knowledge Graph nodes and edges.
"""

from __future__ import annotations

import logging
from typing import Any

from reconx.core.versions.models import HostVersionDossier, ServiceVersionObservation

logger = logging.getLogger("reconx.core.versions.relationships")


class VersionRelationshipBuilder:
    """Builds canonical asset records and relationship edges for identified service versions."""

    @classmethod
    def build_graph_elements(
        cls,
        dossier: HostVersionDossier,
        project_id: str = "default",
    ) -> dict[str, Any]:
        """
        Transform a HostVersionDossier into canonical graph nodes, edges, and observations.
        """
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []
        observations: list[dict[str, Any]] = []

        host_id = f"ipv4:{dossier.canonical_ip}" if ":" not in dossier.canonical_ip else f"ipv6:{dossier.canonical_ip}"
        nodes.append({
            "id": host_id,
            "type": "host",
            "canonical_name": dossier.target,
            "metadata": {
                "ip": dossier.canonical_ip,
                "confirmed_versions": dossier.confirmed_versions_count,
            },
        })

        for v in dossier.observations:
            ver_node_id = f"version:{v.canonical_ip}:{v.port}/{v.transport.lower()}"
            srv_node_id = f"service:{v.canonical_ip}:{v.port}/{v.transport.lower()}"

            # Version node
            nodes.append({
                "id": ver_node_id,
                "type": "software_version",
                "canonical_name": f"{v.product} {v.original_version or '(version masked)'}",
                "metadata": {
                    "product": v.product,
                    "vendor": v.vendor,
                    "version": v.original_version,
                    "disclosure_state": v.disclosure_state.value,
                    "confidence": v.confidence.value,
                    "os_hint": v.os_hint,
                    "os_family": v.os_family,
                    "tool_id": v.tool_id,
                },
            })

            # Edge 1: SERVICE_HAS_VERSION (Service -> Version)
            edges.append({
                "source": srv_node_id,
                "target": ver_node_id,
                "type": "SERVICE_HAS_VERSION",
                "metadata": {"confidence": v.confidence_score},
            })

            # Edge 2: Product entity
            if v.product:
                prod_node_id = f"product:{v.product.lower().replace(' ', '_')}"
                nodes.append({
                    "id": prod_node_id,
                    "type": "product",
                    "canonical_name": v.product,
                    "metadata": {"vendor": v.vendor},
                })
                edges.append({
                    "source": ver_node_id,
                    "target": prod_node_id,
                    "type": "VERSION_OF_PRODUCT",
                    "metadata": {},
                })

            # Edge 3: Operating System hint
            if v.os_hint:
                os_node_id = f"os:{v.os_hint.lower().replace(' ', '_')}"
                nodes.append({
                    "id": os_node_id,
                    "type": "operating_system",
                    "canonical_name": v.os_hint,
                    "metadata": {"family": v.os_family},
                })
                edges.append({
                    "source": ver_node_id,
                    "target": os_node_id,
                    "type": "VERSION_RUNS_ON_OS",
                    "metadata": {},
                })

            # Edge 4: TLS association
            if v.tls_observed:
                tls_id = f"tls:{v.canonical_ip}:{v.port}"
                edges.append({
                    "source": ver_node_id,
                    "target": tls_id,
                    "type": "VERSION_USES_TLS",
                    "metadata": {"version": v.tls_version},
                })

            # Observation record
            observations.append({
                "asset_id": ver_node_id,
                "source": v.tool_id,
                "observation_type": "VERSION_INTELLIGENCE",
                "value": {
                    "product": v.product,
                    "version": v.original_version,
                    "confidence_score": v.confidence_score,
                },
                "confidence": v.confidence.value,
                "observed_at": v.observed_at.isoformat(),
            })

        return {
            "nodes": nodes,
            "edges": edges,
            "observations": observations,
        }
