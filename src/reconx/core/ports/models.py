"""
ReconX Stage 18 — Port Discovery & Network Service Enumeration Data Models.
Provides typed models for ports, protocols, port states, discovery plans,
multi-tool observations, historical transitions, and inventory tracking.
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, Field


class PortProtocol(str, enum.Enum):
    """Network transport protocols supported for port discovery."""
    TCP = "tcp"
    UDP = "udp"


class PortState(str, enum.Enum):
    """
    Canonical normalized port states.
    Preserves fidelity without collapsing ambiguous responses into binary open/closed.
    """
    OPEN = "open"
    CLOSED = "closed"
    FILTERED = "filtered"
    OPEN_FILTERED = "open|filtered"
    UNFILTERED = "unfiltered"
    NO_RESPONSE = "no-response"
    HOST_UNREACHABLE = "host-unreachable"
    UNKNOWN = "unknown"
    ERROR = "error"


class ScanTechnique(str, enum.Enum):
    """Technical discovery mechanisms utilized by underlying engines."""
    TCP_CONNECT = "tcp_connect"
    TCP_SYN = "tcp_syn"
    UDP_PROBE = "udp_probe"
    NATIVE_SOCKET = "native_socket"
    PASSIVE_INTEL = "passive_intel"


class HostState(str, enum.Enum):
    """Observed host availability state."""
    UP = "up"
    DOWN = "down"
    UNKNOWN = "unknown"


class PortScopeMode(str, enum.Enum):
    """Scope enforcement operational modes."""
    AUTHORIZED_ONLY = "authorized_only"
    ALLOW_LOCAL_LAB = "allow_local_lab"
    PERMISSIVE = "permissive"


class TargetScopeSpec(BaseModel):
    """Scope specification defining authorized boundaries for active network probing."""
    authorized_targets: list[str] = Field(default_factory=list, description="Explicitly authorized domains, hostnames, or IPs")
    authorized_cidrs: list[str] = Field(default_factory=list, description="Explicitly authorized CIDR networks")
    excluded_targets: list[str] = Field(default_factory=list, description="Blacklisted hosts or IPs")
    allow_private: bool = Field(default=False, description="Whether RFC1918 private IPs are permitted (internal testing)")
    allow_loopback: bool = Field(default=False, description="Whether loopback 127.0.0.0/8 or ::1 is permitted")


class NormalizedTarget(BaseModel):
    """Structured target specification with validation and scope metadata."""
    raw_target: str
    target_type: str = Field(description="Target classification: domain, ipv4, ipv6, cidr")
    canonical_host: str
    resolved_ips: list[str] = Field(default_factory=list)
    is_in_scope: bool = False
    is_private: bool = False
    is_loopback: bool = False
    scope_violation_reason: Optional[str] = None


class PortObservation(BaseModel):
    """
    Authoritative observation record for a single probed port.
    Preserves raw tool-specific output while presenting canonical normalized state.
    """
    target: str = Field(description="Target hostname or IP address as requested")
    hostname: Optional[str] = Field(default=None, description="Resolved or reverse DNS hostname")
    canonical_ip: str = Field(description="Normalized IPv4 or IPv6 address")
    address_family: str = Field(default="ipv4", description="IP address family: ipv4 or ipv6")
    protocol: PortProtocol = Field(default=PortProtocol.TCP)
    port: int = Field(ge=1, le=65535, description="Port number in range 1-65535")
    state: PortState = Field(description="Normalized port state")
    original_state: str = Field(description="Raw state reported by tool (e.g. syn-ack, open|filtered)")
    reason: Optional[str] = Field(default=None, description="Reason string from probe (e.g. syn-ack, conn-refused)")
    service_hint: Optional[str] = Field(default=None, description="Well-known service name or table match (e.g. http, ssh)")
    banner: Optional[str] = Field(default=None, description="Initial banner bytes received (truncated to 256 bytes)")
    rtt_ms: Optional[float] = Field(default=None, description="Round-trip time in milliseconds")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Observation confidence score")
    tool_id: str = Field(description="Tool identifier: nmap, naabu, native_socket")
    tool_version: Optional[str] = Field(default=None)
    adapter_version: str = Field(default="1.0.0")
    scan_technique: ScanTechnique = Field(default=ScanTechnique.TCP_CONNECT)
    execution_id: str = Field(description="Execution session identifier")
    raw_evidence: Optional[dict[str, Any]] = Field(default=None, description="Raw tool execution telemetry")
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HostPortInventory(BaseModel):
    """Aggregated port inventory for an individual host."""
    target: str
    canonical_ip: Optional[str] = None
    host_state: HostState = HostState.UNKNOWN
    total_ports_probed: int = 0
    open_ports_count: int = 0
    closed_ports_count: int = 0
    filtered_ports_count: int = 0
    ports: list[PortObservation] = Field(default_factory=list)
    scan_duration_seconds: float = 0.0
    tool_id: str = "nmap"
    execution_id: str = ""
    scanned_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PortPreset(BaseModel):
    """Curated port preset definition."""
    id: str
    name: str
    category: str
    description: str
    ports: list[int]
    protocols: list[PortProtocol] = Field(default_factory=lambda: [PortProtocol.TCP])


class PortDiscoveryPlan(BaseModel):
    """Explainable discovery execution plan before execution."""
    targets: list[str]
    normalized_targets: list[NormalizedTarget] = Field(default_factory=list)
    port_spec: str
    effective_ports: list[int] = Field(default_factory=list)
    protocol: PortProtocol = PortProtocol.TCP
    selected_tool: str = "nmap"
    fallback_tool: Optional[str] = None
    fallback_reason: Optional[str] = None
    scan_technique: ScanTechnique = ScanTechnique.TCP_CONNECT
    estimated_probes: int = 0
    rate_limit: int = 1000
    timeout_seconds: float = 3.0
    max_retries: int = 2
    scope_verified: bool = True
    warnings: list[str] = Field(default_factory=list)


class MultiToolComparison(BaseModel):
    """Multi-tool observation correlation record for a specific port."""
    target: str
    port: int
    protocol: PortProtocol
    observations: list[PortObservation] = Field(default_factory=list)
    consensus_state: PortState
    has_conflict: bool = False
    conflict_details: Optional[str] = None
    confidence: float = 1.0


class PortTransition(BaseModel):
    """Temporal state transition for an individual port observation."""
    target: str
    canonical_ip: str
    port: int
    protocol: PortProtocol
    previous_state: Optional[PortState] = None
    current_state: PortState
    transition_type: str = Field(description="NEW_OPEN, CLOSED_CONFIRMED, NOW_FILTERED, STATE_CHANGED, UNCHANGED")
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    details: Optional[str] = None
