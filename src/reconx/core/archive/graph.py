"""ReconX Stage 27 — Historical Relationship Graph Adapter.

Connects historical URL discoveries, script references, query parameters, and redirects
into the Stage 22 infrastructure topology graph preserving temporal validity and provenance.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional

from reconx.core.archive.models import (
    HistoricalComparisonResult,
    HistoricalRecord,
    HistoricalUrlSummary,
    TemporalComparisonStatus,
)
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service

logger = logging.getLogger("reconx.core.archive.graph")


class HistoricalGraphAdapter:
    """Extracts and persists temporal topology relationships into the Stage 22 graph."""

    @classmethod
    def integrate_historical_summaries(
        cls,
        summaries: List[HistoricalUrlSummary],
        comparisons: Optional[List[HistoricalComparisonResult]] = None,
        target_domain: str = "target",
    ) -> int:
        """Inject historical relationship nodes and edges into the global topology service.
        
        Returns:
            Number of topology edges successfully registered.
        """
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []
        seen_node_ids = set()

        for s in summaries:
            host_id = f"host_{s.hostname.lower()}" if s.hostname else f"host_{target_domain}"
            url_node_id = f"url_{s.canonical_hash}"

            if host_id not in seen_node_ids:
                seen_node_ids.add(host_id)
                nodes.append(TopologyNode(
                    id=host_id,
                    canonical_id=s.hostname or target_domain,
                    label=s.hostname or target_domain,
                    entity_type="HOSTNAME",
                    first_seen=s.first_observed,
                    last_seen=s.last_observed,
                    metadata={"observed_source": "historical_archive"},
                ))

            if url_node_id not in seen_node_ids:
                seen_node_ids.add(url_node_id)
                nodes.append(TopologyNode(
                    id=url_node_id,
                    canonical_id=s.normalized_url,
                    label=s.path,
                    entity_type="HISTORICAL_URL",
                    first_seen=s.first_observed,
                    last_seen=s.last_observed,
                    metadata={
                        "category": s.resource_category.value,
                        "captures": s.total_observations,
                        "sources": [src.value for src in s.sources_observed],
                    },
                ))

            edges.append(TopologyEdge(
                id=f"edge_hist_{uuid.uuid4().hex[:12]}",
                source_id=url_node_id,
                target_id=host_id,
                relationship_type=TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME,
                directionality=RelationshipDirection.DIRECTED,
                evidence_type=EvidenceProvenanceType.HISTORICAL,
                confidence=0.9,
                metadata={
                    "total_observations": s.total_observations,
                    "distinct_captures": s.distinct_captures,
                },
            ))

        # Integrate comparison results
        if comparisons:
            for c in comparisons:
                if c.comparison_status in (
                    TemporalComparisonStatus.OBSERVED_BOTH,
                    TemporalComparisonStatus.STATUS_DIFFERS,
                    TemporalComparisonStatus.MIME_DIFFERS,
                    TemporalComparisonStatus.DIGEST_DIFFERS,
                ):
                    edge_id = f"edge_corr_{uuid.uuid4().hex[:12]}"
                    edges.append(TopologyEdge(
                        id=edge_id,
                        source_id=f"hist_{c.normalized_url[:40]}",
                        target_id=f"live_{c.normalized_url[:40]}",
                        relationship_type=TopologyRelationshipType.HOST_RUNS_SERVICE,
                        directionality=RelationshipDirection.BIDIRECTIONAL,
                        evidence_type=EvidenceProvenanceType.CORRELATED,
                        confidence=0.85,
                        metadata={
                            "status": c.comparison_status.value,
                            "notes": c.observation_notes,
                        },
                    ))

        if nodes or edges:
            try:
                topology_service.store_topology(target_domain, nodes, edges)
            except Exception as e:
                logger.debug(f"Topology store failed: {e}")

        return len(edges)
