"""
ReconX Stage 19 — Service Identification, Protocol Recognition & Network Service Classification API.
Provides REST endpoints for single-port protocol identification, host service dossiers,
pre-scan identification planning, protocol catalogue lookup, multi-source consensus, and drift tracking.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.ports.models import TargetScopeSpec
from reconx.core.services.models import (
    HostServiceDossier,
    MultiSourceServiceComparison,
    ProtocolEntry,
    ServiceIdentificationPlan,
    ServiceObservation,
    ServiceTransition,
)
from reconx.core.services.service import service_identification_service

router = APIRouter(prefix="", tags=["services"])


class ServiceIdentifyAPIRequest(BaseModel):
    """Payload for identifying a single port service."""
    target: str = Field(..., description="Target domain, hostname, or IP address")
    port: int = Field(..., ge=1, le=65535, description="Port number to identify")
    transport: str = Field("tcp", description="Transport protocol: tcp or udp")
    protocol: Optional[str] = Field(None, description="Protocol candidate hint (e.g. ssh, http, mysql)")
    tool: str = Field("native_prober", description="Detector tool: native_prober, nmap, or zgrab2")
    timeout: float = Field(3.0, ge=0.5, le=30.0, description="Probe timeout in seconds")
    allow_private: bool = Field(False, description="Authorize RFC1918 private IP ranges")
    allow_loopback: bool = Field(False, description="Authorize loopback ranges")


class ServiceFromPortsAPIRequest(BaseModel):
    """Payload for identifying services across multiple ports on a target."""
    target: str = Field(..., description="Target host or IP address")
    ports: Optional[list[int]] = Field(None, description="Optional explicit port list; defaults to Stage 18 inventory open ports")
    tool: str = Field("native_prober", description="Detector tool: native_prober or nmap")
    concurrency: int = Field(5, ge=1, le=20, description="Max concurrent prober tasks")
    timeout: float = Field(3.0, ge=0.5, le=30.0, description="Timeout per probe")
    allow_private: bool = Field(False, description="Authorize RFC1918 private ranges")
    allow_loopback: bool = Field(False, description="Authorize loopback addresses")


class ServicePlanAPIRequest(BaseModel):
    """Payload for generating an explainable pre-scan service identification plan."""
    target: str = Field(..., description="Target domain or IP address")
    ports: list[int] = Field(..., description="List of ports to probe")
    preferred_tool: str = Field("auto", description="Preferred detector tool")
    max_ports_budget: int = Field(1000, description="Maximum allowable port probe budget")
    allow_private: bool = Field(False, description="Authorize private IP ranges")
    allow_loopback: bool = Field(False, description="Authorize loopback ranges")


class ServiceCompareAPIRequest(BaseModel):
    """Payload for comparing findings across multiple detector engines."""
    target: str = Field(..., description="Target host")
    port: int = Field(..., ge=1, le=65535, description="Port number to compare")
    transport: str = Field("tcp", description="Transport protocol: tcp or udp")
    tools: list[str] = Field(default_factory=lambda: ["native_prober", "nmap"], description="Tools to compare")
    allow_private: bool = Field(False, description="Authorize private IPs")
    allow_loopback: bool = Field(False, description="Authorize loopback")


@router.post("/identify", response_model=ServiceObservation, summary="Identify Single Port Service")
async def identify_service_endpoint(payload: ServiceIdentifyAPIRequest):
    """Execute protocol and service identification on a single port."""
    scope = TargetScopeSpec(
        allow_private=payload.allow_private,
        allow_loopback=payload.allow_loopback,
    )
    try:
        return await service_identification_service.identify_service(
            target=payload.target,
            port=payload.port,
            transport=payload.transport,
            protocol=payload.protocol,
            tool=payload.tool,
            scope=scope,
            timeout=payload.timeout,
        )
    except PermissionError as pe:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(pe))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.post("/from-ports", response_model=HostServiceDossier, summary="Identify Services Across Ports")
async def from_ports_endpoint(payload: ServiceFromPortsAPIRequest):
    """Identify services on all open ports from Stage 18 inventory or an explicit list."""
    scope = TargetScopeSpec(
        allow_private=payload.allow_private,
        allow_loopback=payload.allow_loopback,
    )
    try:
        return await service_identification_service.identify_host_services(
            target=payload.target,
            ports=payload.ports,
            tool=payload.tool,
            scope=scope,
            concurrency=payload.concurrency,
            timeout=payload.timeout,
        )
    except PermissionError as pe:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(pe))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.post("/plan", response_model=ServiceIdentificationPlan, summary="Generate Explainable Identification Plan")
def plan_identification_endpoint(payload: ServicePlanAPIRequest):
    """Calculate pre-probe execution plan, port-protocol mappings, and scope verification."""
    scope = TargetScopeSpec(
        allow_private=payload.allow_private,
        allow_loopback=payload.allow_loopback,
    )
    return service_identification_service.plan_identification(
        target=payload.target,
        ports=payload.ports,
        preferred_tool=payload.preferred_tool,
        scope=scope,
        max_ports_budget=payload.max_ports_budget,
    )


@router.get("/catalogue", response_model=list[ProtocolEntry], summary="List Protocol Recognition Catalogue")
def list_catalogue_endpoint(category: Optional[str] = Query(None, description="Optional category filter (web, db, mail, etc.)")):
    """Retrieve all 32 catalogued network services and protocol definitions."""
    return service_identification_service.list_protocols(category=category)


@router.get("/target/{target}", response_model=Optional[HostServiceDossier], summary="Get Latest Service Dossier for Target")
def get_target_dossier_endpoint(target: str):
    """Retrieve latest cached service dossier for target host."""
    dossier = service_identification_service.history_tracker.get_latest_dossier(target)
    if not dossier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No service dossier found for target {target}")
    return dossier


@router.get("/history/{target}", response_model=list[ServiceTransition], summary="Get Service Drift History")
def get_service_history_endpoint(target: str):
    """Retrieve temporal drift transitions across sequential scans for target."""
    return service_identification_service.get_history(target)


@router.post("/compare", response_model=MultiSourceServiceComparison, summary="Compare Detection Across Tools")
async def compare_sources_endpoint(payload: ServiceCompareAPIRequest):
    """Correlate service observations across multiple detectors and resolve consensus."""
    scope = TargetScopeSpec(
        allow_private=payload.allow_private,
        allow_loopback=payload.allow_loopback,
    )
    try:
        return await service_identification_service.compare_sources(
            target=payload.target,
            port=payload.port,
            transport=payload.transport,
            tools=payload.tools,
            scope=scope,
        )
    except PermissionError as pe:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(pe))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.get("/tools", response_model=list[dict[str, Any]], summary="List Supported Service Detectors")
def list_tools_endpoint():
    """Retrieve available service detectors and installation status."""
    return service_identification_service.list_tools()
