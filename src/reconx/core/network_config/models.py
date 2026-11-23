"""
ReconX Stage 23 — Network Tool Configuration, Advanced Parameter Parity & Unified Network Workflow Models.
Structured models for network tool inventory, typed parameter definitions, boolean toggles,
universal serialization, configuration profiles across 10 domains, and multi-stage workflow controls.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import hashlib
from typing import Any, Dict, List, Optional, Set

from pydantic import BaseModel, ConfigDict, Field


class NetworkToolCategory(str, Enum):
    """Functional taxonomy of network reconnaissance tools."""
    PORT_DISCOVERY = "PORT_DISCOVERY"
    SERVICE_DETECTION = "SERVICE_DETECTION"
    VERSION_INTELLIGENCE = "VERSION_INTELLIGENCE"
    TLS_INTELLIGENCE = "TLS_INTELLIGENCE"
    DNS_SUPPORT = "DNS_SUPPORT"
    NATIVE_COLLECTOR = "NATIVE_COLLECTOR"


class ExecutionReadiness(str, Enum):
    """Tool execution readiness classification."""
    INSTALLED_ACTIVE = "INSTALLED_ACTIVE"
    INSTALLED_SUPPORTED = "INSTALLED_SUPPORTED"
    PREVIEW_FALLBACK = "PREVIEW_FALLBACK"
    PROHIBITED_RETIRED = "PROHIBITED_RETIRED"
    NOT_INSTALLED = "NOT_INSTALLED"


class SecurityLevel(str, Enum):
    """Security classification for tool arguments."""
    SAFE = "SAFE"
    RESTRICTED = "RESTRICTED"
    EXCLUDED = "EXCLUDED"


class ParameterExposureStatus(str, Enum):
    """Visibility of parameter across interfaces."""
    EXPOSED = "EXPOSED"
    INTERNAL = "INTERNAL"
    UNSUPPORTED = "UNSUPPORTED"
    EXCLUDED = "EXCLUDED"


class BooleanToggleMode(str, Enum):
    """Semantics of boolean option serialization."""
    POSITIVE_FLAG = "POSITIVE_FLAG"       # Flag present when True, omitted when False (e.g. -sV)
    NEGATIVE_FLAG = "NEGATIVE_FLAG"       # Flag present when False, omitted when True (e.g. -Pn, -n)
    EXPLICIT_VALUE = "EXPLICIT_VALUE"     # Passes explicit true/false value (e.g. --active=true)
    INVERSE_FLAG = "INVERSE_FLAG"         # Flag explicitly inverts tool default (e.g. --no-color)
    NONE = "NONE"                         # Non-boolean parameter


class NetworkProfileDomain(str, Enum):
    """10 authoritative domains for unified network configuration profiles."""
    PORT_DISCOVERY = "PORT_DISCOVERY"
    TCP_DISCOVERY = "TCP_DISCOVERY"
    UDP_DISCOVERY = "UDP_DISCOVERY"
    HOST_DISCOVERY = "HOST_DISCOVERY"
    SERVICE_IDENTIFICATION = "SERVICE_IDENTIFICATION"
    VERSION_BANNER = "VERSION_BANNER"
    TLS_COLLECTION = "TLS_COLLECTION"
    CERTIFICATE_COLLECTION = "CERTIFICATE_COLLECTION"
    NETWORK_RELATIONSHIP = "NETWORK_RELATIONSHIP"
    COMBINED_NETWORK_RECON = "COMBINED_NETWORK_RECON"


class NetworkToolInventoryItem(BaseModel):
    """Comprehensive inventory record for an adopted or evaluated network tool."""
    model_config = ConfigDict(extra="ignore")

    tool_id: str
    name: str
    category: NetworkToolCategory
    installed_version: Optional[str] = None
    executable_path: Optional[str] = None
    discovery_method: str = "PATH_LOOKUP"
    supported_os: List[str] = Field(default_factory=lambda: ["linux", "darwin", "windows"])
    documentation_url: str = ""
    license: str = ""
    maintenance_status: str = "ACTIVE"
    adapter_class: str = ""
    registry_status: str = "REGISTERED"
    readiness: ExecutionReadiness = ExecutionReadiness.NOT_INSTALLED
    parameter_registry_integrated: bool = True
    cli_integrated: bool = True
    api_integrated: bool = True
    dashboard_integrated: bool = True
    output_formats: List[str] = Field(default_factory=lambda: ["text", "json"])
    compatibility_notes: str = ""

    @property
    def is_installed(self) -> bool:
        """Convenience property indicating whether tool binary is present and ready on host."""
        return self.readiness == ExecutionReadiness.INSTALLED_ACTIVE


class NetworkParameterDefinition(BaseModel):
    """Authoritative parameter definition complying with Stage 23 specification."""
    model_config = ConfigDict(extra="ignore")

    parameter_id: str                      # Unique stable identifier e.g. "nmap.syn_scan"
    tool_id: str                           # Exact tool identifier e.g. "nmap"
    version: str = ">=7.0"                 # Supported version or version range
    argument: str                          # Exact flag spelling e.g. "-sS"
    short_form: Optional[str] = None       # Short option e.g. "-sS"
    long_form: Optional[str] = None        # Long option e.g. "--syn"
    description: str                       # Verified purpose
    param_type: str                        # boolean, string, integer, port_list, cidr, enum, etc.
    default: Any = None                    # Actual tool default
    allowed_values: Optional[List[str]] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    repeatability: str = "single"          # "single" or "repeatable"
    required: bool = False
    dependencies: List[str] = Field(default_factory=list)
    conflicts: List[str] = Field(default_factory=list)
    serialization: str = "FLAG_VALUE_SPACE"# BOOLEAN_SWITCH, FLAG_VALUE_SPACE, FLAG_VALUE_EQUAL, POSITIONAL
    security_level: SecurityLevel = SecurityLevel.SAFE
    cli_status: ParameterExposureStatus = ParameterExposureStatus.EXPOSED
    api_status: ParameterExposureStatus = ParameterExposureStatus.EXPOSED
    gui_status: ParameterExposureStatus = ParameterExposureStatus.EXPOSED
    execution_status: str = "VERIFIED"     # VERIFIED, UNVERIFIED, SIMULATED
    boolean_toggle_mode: BooleanToggleMode = BooleanToggleMode.NONE
    omitted_behavior: str = "PRESERVE_DEFAULT"
    unsupported_reason: Optional[str] = None


class NetworkParameterValidationResult(BaseModel):
    """Validation response for a set of tool options."""
    model_config = ConfigDict(extra="ignore")

    tool_id: str
    is_valid: bool
    sanitized_options: Dict[str, Any] = Field(default_factory=dict)
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    effective_defaults_applied: Dict[str, Any] = Field(default_factory=dict)


class NetworkProfileLimits(BaseModel):
    """Operational constraints, rate limits, and budgets for a profile."""
    model_config = ConfigDict(extra="ignore")

    max_rate_pps: int = 1000               # Packets per second limit
    max_concurrency: int = 25              # Concurrent workers/threads
    timeout_seconds: int = 60              # Overall step timeout
    probe_timeout_ms: int = 1500           # Single probe timeout
    max_retries: int = 1                   # Retry count on failure
    max_output_size_mb: int = 50           # Raw output capture ceiling
    allow_private_ranges: bool = False     # Authorization for RFC 1918 / loopback targets


class NetworkWorkflowStepConfig(BaseModel):
    """Configuration for an individual tool execution step in a workflow."""
    model_config = ConfigDict(extra="ignore")

    step_id: str
    tool_id: str
    stage: str                             # PORT_DISCOVERY, SERVICE_DETECTION, VERSION_BANNER, TLS, TOPOLOGY
    is_optional: bool = False
    fallback_tool_id: Optional[str] = None
    options: Dict[str, Any] = Field(default_factory=dict)
    timeout_seconds: int = 30


class NetworkConfigurationProfile(BaseModel):
    """Unified network configuration profile across 10 functional domains."""
    model_config = ConfigDict(extra="ignore")

    profile_id: str
    name: str
    domain: NetworkProfileDomain
    description: str
    version: str = "1.0.0"
    is_builtin: bool = True
    target_scope: str = "IN_SCOPE"
    limits: NetworkProfileLimits = Field(default_factory=NetworkProfileLimits)
    tool_configurations: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    workflow_steps: List[NetworkWorkflowStepConfig] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class NetworkWorkflowPlan(BaseModel):
    """Dry-run execution plan compiled from a target and configuration profile."""
    model_config = ConfigDict(extra="ignore")

    plan_id: str
    target: str
    profile_id: str
    profile_name: str
    domain: NetworkProfileDomain
    stages: List[str]
    steps: List[NetworkWorkflowStepConfig]
    dry_run_commands: Dict[str, List[str]] = Field(default_factory=dict)
    safe_command_previews: Dict[str, str] = Field(default_factory=dict)
    limits: NetworkProfileLimits
    estimated_duration_seconds: int = 60
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def compute_plan_id(cls, target: str, profile_id: str) -> str:
        """Deterministic identity for a compiled workflow plan."""
        seed = f"{target.strip().lower()}:{profile_id}:{datetime.now(timezone.utc).date().isoformat()}"
        return f"plan-{hashlib.sha256(seed.encode()).hexdigest()[:16]}"
