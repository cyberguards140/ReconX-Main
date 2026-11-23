"""ReconX Stage 30 — Web Application Structure Mapping & Resource Relationship Intelligence.

Provides unified mapping of logical application boundaries, page inventories,
URL hierarchies, resource relationship dependencies, client-side routes, API references,
form metadata, component classifications, and Network Topology Graph integration.
"""

from reconx.core.app_structure.boundary import ApplicationBoundaryResolver
from reconx.core.app_structure.catalogue import get_stage30_app_structure_catalogue
from reconx.core.app_structure.classifier import (
    ArchitectureClassifier,
    ComponentClassifier,
)
from reconx.core.app_structure.comparison import ApplicationStructureComparator
from reconx.core.app_structure.graph import ApplicationGraphAdapter
from reconx.core.app_structure.hierarchy import HierarchyNode, UrlHierarchyBuilder
from reconx.core.app_structure.inventory import PageInventoryManager
from reconx.core.app_structure.models import (
    ApplicationApiReference,
    ApplicationArchitectureType,
    ApplicationBoundary,
    ApplicationBoundaryType,
    ApplicationForm,
    ApplicationPage,
    ApplicationReference,
    ApplicationResource,
    ApplicationRoute,
    ApplicationStructureComparison,
    ApplicationStructureConfig,
    ApplicationStructureSnapshot,
    ComponentCategory,
    RelationshipProvenance,
    ResourceRelationshipType,
    StructuralChangeType,
)
from reconx.core.app_structure.relationships import ResourceRelationshipExtractor
from reconx.core.app_structure.service import (
    ApplicationStructureService,
    application_structure_service,
)

__all__ = [
    "ApplicationBoundaryResolver",
    "get_stage30_app_structure_catalogue",
    "ArchitectureClassifier",
    "ComponentClassifier",
    "ApplicationStructureComparator",
    "ApplicationGraphAdapter",
    "HierarchyNode",
    "UrlHierarchyBuilder",
    "PageInventoryManager",
    "ApplicationApiReference",
    "ApplicationArchitectureType",
    "ApplicationBoundary",
    "ApplicationBoundaryType",
    "ApplicationForm",
    "ApplicationPage",
    "ApplicationReference",
    "ApplicationResource",
    "ApplicationRoute",
    "ApplicationStructureComparison",
    "ApplicationStructureConfig",
    "ApplicationStructureSnapshot",
    "ComponentCategory",
    "RelationshipProvenance",
    "ResourceRelationshipType",
    "StructuralChangeType",
    "ResourceRelationshipExtractor",
    "ApplicationStructureService",
    "application_structure_service",
]
