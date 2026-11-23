"""
ReconX Stage 22 — Network Relationship Mapping, Infrastructure Topology & Asset Graph Intelligence.
Exposes public models, extraction engine, graph traversal, topology views, and master service.
"""

from reconx.core.topology.extraction import (
    RelationshipExtractionEngine,
    relationship_extraction_engine,
)
from reconx.core.topology.graph import (
    TopologyGraphEngine,
    topology_graph_engine,
)
from reconx.core.topology.history import (
    TopologyHistoryTracker,
    topology_history_tracker,
)
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    InfrastructureDependency,
    RelationshipDirection,
    TopologyComparison,
    TopologyEdge,
    TopologyGraphQuery,
    TopologyNode,
    TopologyRelationshipType,
    TopologyView,
    TopologyViewType,
)
from reconx.core.topology.service import (
    TopologyIntelligenceService,
    topology_service,
)
from reconx.core.topology.topology import (
    InfrastructureTopologyAnalyzer,
    infrastructure_topology_analyzer,
)
from reconx.core.topology.types import (
    RELATIONSHIP_METADATA_CATALOG,
    RelationshipMetadata,
    get_relationship_metadata,
    list_dependency_relationships,
    list_relationships_for_view,
)

__all__ = [
    # Models
    "RelationshipDirection",
    "EvidenceProvenanceType",
    "TopologyRelationshipType",
    "TopologyNode",
    "TopologyEdge",
    "InfrastructureDependency",
    "TopologyViewType",
    "TopologyView",
    "TopologyGraphQuery",
    "TopologyComparison",
    # Types & Catalog
    "RelationshipMetadata",
    "RELATIONSHIP_METADATA_CATALOG",
    "get_relationship_metadata",
    "list_relationships_for_view",
    "list_dependency_relationships",
    # Extraction
    "RelationshipExtractionEngine",
    "relationship_extraction_engine",
    # Graph Engine
    "TopologyGraphEngine",
    "topology_graph_engine",
    # Topology Analyzer
    "InfrastructureTopologyAnalyzer",
    "infrastructure_topology_analyzer",
    # History Tracker
    "TopologyHistoryTracker",
    "topology_history_tracker",
    # Master Service
    "TopologyIntelligenceService",
    "topology_service",
]
