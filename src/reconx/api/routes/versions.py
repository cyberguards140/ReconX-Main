"""
ReconX Stage 20 — Service Version, Product Fingerprinting & Banner Intelligence REST API.
Provides authenticated endpoints for service version detection, pre-probe planning,
fingerprint catalogue inspection, multi-source consensus correlation, and temporal drift tracking.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.ports.models import TargetScopeSpec
from reconx.core.versions.models import (
    HostVersionDossier,
    ProductFingerprintDefinition,
    ServiceVersionObservation,
    VersionComparison,
    VersionDetectionPlan,
    VersionTransition,
)
from reconx.core.versions.service import version_intelligence_service

router = APIRouter(prefix="", tags=["versions"])


class VersionDetectAPIRequest(BaseModel):
    """Payload for detecting version and banner on a single endpoint."""
    target: str = Field(..., description="Target domain, hostname, or IP address")
    port: int = Field(..., ge=1, le=65535, description="Port number to inspect")
    transport: str = Field("tcp", description="Transport layer: tcp or udp")
    protocol: Optional[str] = Field(None, description="Protocol candidate hint (e.g. http, ssh, mysql)")
    tool: str = Field("native", description="Detector engine: native or nmap")
    timeout: float = Field(3.0, ge=0.5, le=30.0, description="Probe timeout in seconds")
    allow_private: bool = Field(False, description="Authorize RFC1918 private IP ranges")
    allow_loopback: bool = Field(False, description="Authorize loopback ranges")


class VersionFromServicesAPIRequest(BaseModel):
    """Payload for detecting versions across multiple endpoints on a target host."""
    target: str = Field(..., description="Target host or IP address")
    ports: Optional[list[int]] = Field(None, description="Optional explicit port list; defaults to Stage 19 service observations")
    tool: str = Field("native", description="Detector engine: native or nmap")
    concurrency: int = Field(5, ge=1, le=20, description="Max concurrent probe tasks")
    timeout: float = Field(3.0, ge=0.5, le=30.0, description="Timeout per probe")
    allow_private: bool = Field(False, description="Authorize RFC1918 private ranges")
    allow_loopback: bool = Field(False, description="Authorize loopback addresses")


class VersionPlanAPIRequest(BaseModel):
    """Payload for generating an explainable pre-scan version detection plan."""
    target: str = Field(..., description="Target domain, hostname, or IP address")
    endpoints: list[dict[str, Any]] = Field(..., description="List of endpoint dicts with 'port', 'transport', 'protocol'")
    preferred_tool: str = Field("auto", description="Preferred detector tool")
    max_endpoints_budget: int = Field(500, description="Maximum allowable endpoint budget")
    allow_private: bool = Field(False, description="Authorize private IP ranges")
    allow_loopback: bool = Field(False, description="Authorize loopback ranges")


class VersionCompareAPIRequest(BaseModel):
    """Payload for comparing findings across multiple detector engines."""
    target: str = Field(..., description="Target host")
    port: int = Field(..., ge=1, le=65535, description="Port number to compare")
    transport: str = Field("tcp", description="Transport layer: tcp or udp")
    tools: list[str] = Field(default_factory=lambda: ["native", "nmap"], description="Tools to compare")
    allow_private: bool = Field(False, description="Authorize private IPs")
    allow_loopback: bool = Field(False, description="Authorize loopback")


@router.post("/detect", response_model=ServiceVersionObservation, summary="Detect Single Endpoint Version")
async def detect_version_endpoint(payload: VersionDetectAPIRequest):
    """Collect banner and extract software product and version on a single endpoint."""
    scope = TargetScopeSpec(
        allow_private=payload.allow_private,
        allow_loopback=payload.allow_loopback,
    )
    try:
        return await version_intelligence_service.detect_service_version(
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


@router.post("/from-services", response_model=HostVersionDossier, summary="Detect Versions Across Services")
async def from_services_endpoint(payload: VersionFromServicesAPIRequest):
    """Detect product versions across all active services identified in Stage 19."""
    scope = TargetScopeSpec(
        allow_private=payload.allow_private,
        allow_loopback=payload.allow_loopback,
    )
    try:
        return await version_intelligence_service.detect_host_versions(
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


@router.post("/plan", response_model=VersionDetectionPlan, summary="Generate Explainable Detection Plan")
def plan_detection_endpoint(payload: VersionPlanAPIRequest):
    """Calculate pre-probe execution plan, budget limits, and scope verification."""
    scope = TargetScopeSpec(
        allow_private=payload.allow_private,
        allow_loopback=payload.allow_loopback,
    )
    return version_intelligence_service.plan_detection(
        target=payload.target,
        endpoints=payload.endpoints,
        preferred_tool=payload.preferred_tool,
        scope=scope,
        max_endpoints_budget=payload.max_endpoints_budget,
    )


@router.get("/fingerprints", response_model=list[ProductFingerprintDefinition], summary="List Fingerprint Catalogue")
def list_fingerprints_endpoint():
    """Retrieve all registered product and vendor fingerprint definitions."""
    return version_intelligence_service.list_fingerprints()


@router.get("/target/{target}", response_model=Optional[HostVersionDossier], summary="Get Latest Version Dossier for Target")
def get_target_version_dossier_endpoint(target: str):
    """Retrieve latest cached version dossier for target host."""
    dossier = version_intelligence_service.history_tracker.get_latest_dossier(target)
    if not dossier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No version dossier found for target {target}")
    return dossier


@router.get("/history/{target}", response_model=list[VersionTransition], summary="Get Version Drift History")
def get_version_history_endpoint(target: str):
    """Retrieve temporal drift transitions across sequential scans for target."""
    return version_intelligence_service.get_history(target)


@router.post("/compare", response_model=VersionComparison, summary="Compare Version Detection Across Tools")
async def compare_sources_endpoint(payload: VersionCompareAPIRequest):
    """Correlate version observations across multiple detectors and resolve consensus."""
    scope = TargetScopeSpec(
        allow_private=payload.allow_private,
        allow_loopback=payload.allow_loopback,
    )
    try:
        return await version_intelligence_service.compare_sources(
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


@router.get("/tools", response_model=list[dict[str, Any]], summary="List Supported Version Detectors")
def list_tools_endpoint():
    """Retrieve available service version detectors and installation status."""
    return version_intelligence_service.list_tools()
