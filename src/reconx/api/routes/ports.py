"""
ReconX Stage 18 — Port Discovery & Network Service Enumeration REST API Endpoints.
Provides authenticated endpoints for active port discovery, discovery planning,
curated presets, multi-tool consensus comparison, historical tracking, and tool health.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.ports.models import (
    HostPortInventory,
    MultiToolComparison,
    PortDiscoveryPlan,
    PortPreset,
    PortProtocol,
    PortTransition,
    ScanTechnique,
    TargetScopeSpec,
)
from reconx.core.ports.service import port_discovery_service

router = APIRouter(prefix="", tags=["ports"])


class PortScanAPIRequest(BaseModel):
    """Payload for initiating an active port discovery scan."""
    target: str = Field(..., description="Target domain, hostname, or IP address to scan")
    ports: str = Field("top_100", description="Port range, list, or preset name (e.g. '80,443', 'web', 'top_10')")
    protocol: str = Field("tcp", description="Transport protocol: tcp or udp")
    tool: str = Field("auto", description="Scanner engine: auto, nmap, naabu, native")
    timing: str = Field("-T4", description="Nmap timing template (-T0 to -T5)")
    timeout: float = Field(2.0, ge=0.1, le=30.0, description="Probe timeout in seconds")
    allow_private: bool = Field(False, description="Authorize scanning RFC1918 private IP ranges")
    allow_loopback: bool = Field(False, description="Authorize scanning loopback ranges")


class PortPlanAPIRequest(BaseModel):
    """Payload for generating an explainable pre-scan discovery plan."""
    targets: list[str] = Field(..., description="List of target domains, hostnames, or IP addresses")
    ports: str = Field("top_100", description="Port range, list, or preset name")
    protocol: str = Field("tcp", description="Transport protocol: tcp or udp")
    tool: str = Field("auto", description="Preferred scanner engine")
    budget_max_probes: int = Field(65535, description="Maximum allowable packet/probe volume budget")
    allow_private: bool = Field(False, description="Authorize scanning private IP ranges")
    allow_loopback: bool = Field(False, description="Authorize scanning loopback ranges")


class MultiToolCompareAPIRequest(BaseModel):
    """Payload for comparing findings across multiple scanner engines."""
    target: str = Field(..., description="Target host to scan")
    ports: str = Field("web", description="Port range or preset to test")
    tools: list[str] = Field(default_factory=lambda: ["native", "nmap"], description="Tools to compare")
    allow_private: bool = Field(False, description="Authorize private IPs")
    allow_loopback: bool = Field(False, description="Authorize loopback")


@router.post("/scan", response_model=HostPortInventory)
async def scan_endpoint(request: PortScanAPIRequest) -> HostPortInventory:
    """Execute port discovery against target with scope validation and normalized telemetry."""
    proto = PortProtocol.UDP if request.protocol.lower() == "udp" else PortProtocol.TCP
    scope = TargetScopeSpec(
        allow_private=request.allow_private,
        allow_loopback=request.allow_loopback,
    )
    try:
        return await port_discovery_service.scan_target(
            target=request.target,
            port_spec=request.ports,
            protocol=proto,
            tool=request.tool,
            timing=request.timing,
            timeout_seconds=request.timeout,
            scope=scope,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Port scan execution failed: {e}",
        )


@router.post("/plan", response_model=PortDiscoveryPlan)
async def plan_endpoint(request: PortPlanAPIRequest) -> PortDiscoveryPlan:
    """Calculate an explainable execution plan prior to launching active scans."""
    proto = PortProtocol.UDP if request.protocol.lower() == "udp" else PortProtocol.TCP
    scope = TargetScopeSpec(
        allow_private=request.allow_private,
        allow_loopback=request.allow_loopback,
    )
    return port_discovery_service.plan_discovery(
        targets=request.targets,
        port_spec=request.ports,
        protocol=proto,
        preferred_tool=request.tool,
        budget_max_probes=request.budget_max_probes,
        scope=scope,
    )


@router.get("/presets", response_model=list[PortPreset])
async def presets_endpoint() -> list[PortPreset]:
    """Retrieve catalog of all standardized port presets."""
    return port_discovery_service.list_presets()


@router.get("/inventory/{target}", response_model=HostPortInventory)
async def get_inventory_endpoint(target: str) -> HostPortInventory:
    """Retrieve the most recent recorded port discovery inventory for target."""
    inv = port_discovery_service.get_inventory(target)
    if not inv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No port discovery observations found for target '{target}'",
        )
    return inv


@router.get("/history/{target}", response_model=list[PortTransition])
async def get_history_endpoint(target: str) -> list[PortTransition]:
    """Retrieve historical state transitions and drift telemetry for target."""
    return port_discovery_service.get_history(target)


@router.post("/compare", response_model=list[MultiToolComparison])
async def compare_endpoint(request: MultiToolCompareAPIRequest) -> list[MultiToolComparison]:
    """Execute multi-scanner discovery and return correlated consensus analysis."""
    scope = TargetScopeSpec(
        allow_private=request.allow_private,
        allow_loopback=request.allow_loopback,
    )
    return await port_discovery_service.compare_tools(
        target=request.target,
        port_spec=request.ports,
        tools=request.tools,
        scope=scope,
    )


@router.get("/tools", response_model=list[dict[str, Any]])
async def get_tools_endpoint() -> list[dict[str, Any]]:
    """Query scanner ecosystem health, versions, privilege requirements, and capabilities."""
    return port_discovery_service.list_tools()
