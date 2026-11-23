"""
ReconX Stage 18 — Port Discovery & Advanced Network Service Enumeration.
"""

from reconx.core.ports.correlation import PortCorrelationEngine
from reconx.core.ports.history import PortHistoryTracker
from reconx.core.ports.models import (
    HostPortInventory,
    HostState,
    MultiToolComparison,
    NormalizedTarget,
    PortDiscoveryPlan,
    PortObservation,
    PortPreset,
    PortProtocol,
    PortScopeMode,
    PortState,
    PortTransition,
    ScanTechnique,
    TargetScopeSpec,
)
from reconx.core.ports.naabu_prober import NaabuPortProber
from reconx.core.ports.nmap_prober import NmapPortProber
from reconx.core.ports.normalizer import PortNormalizer, PortScopeValidator
from reconx.core.ports.planner import PortDiscoveryPlanner
from reconx.core.ports.presets import PortPresetRegistry, port_preset_registry
from reconx.core.ports.prober import NativeSocketProber
from reconx.core.ports.relationships import PortRelationshipBuilder
from reconx.core.ports.service import PortDiscoveryService, port_discovery_service

__all__ = [
    "PortProtocol",
    "PortState",
    "ScanTechnique",
    "HostState",
    "PortScopeMode",
    "TargetScopeSpec",
    "NormalizedTarget",
    "PortObservation",
    "HostPortInventory",
    "PortPreset",
    "PortDiscoveryPlan",
    "MultiToolComparison",
    "PortTransition",
    "PortNormalizer",
    "PortScopeValidator",
    "PortPresetRegistry",
    "port_preset_registry",
    "NativeSocketProber",
    "NmapPortProber",
    "NaabuPortProber",
    "PortDiscoveryPlanner",
    "PortCorrelationEngine",
    "PortHistoryTracker",
    "PortRelationshipBuilder",
    "PortDiscoveryService",
    "port_discovery_service",
]
