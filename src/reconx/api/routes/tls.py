"""
ReconX Stage 21 — TLS Intelligence & Cryptographic Configuration Analysis REST API.
Provides endpoints for TLS configuration collection, pre-scan planning,
cipher suite inspection, STARTTLS probing, historical drift, and tool readiness.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.tls.ciphers import cipher_registry
from reconx.core.tls.models import (
    HostTLSDossier,
    TLSCipherSuite,
    TLSCollectionPlan,
    TLSComparison,
    TLSObservation,
)
from reconx.core.tls.planner import tls_planner
from reconx.core.tls.service import tls_service

router = APIRouter(prefix="", tags=["tls"])


class TLSScanAPIRequest(BaseModel):
    """Request payload for running TLS discovery on target."""
    target: str = Field(..., description="Target hostname, domain, or IP address")
    ports: Optional[list[int]] = Field(default_factory=lambda: [443, 8443], description="Ports to probe")
    sni: Optional[str] = Field(None, description="SNI hostname override")
    tool: str = Field("auto", description="Tool: auto, native, openssl, nmap")
    timeout: float = Field(5.0, ge=0.5, le=30.0, description="Handshake timeout in seconds")
    allow_private: bool = Field(False, description="Authorize RFC 1918 / loopback targets")


class TLSPlanAPIRequest(BaseModel):
    """Request payload for generating a scoped TLS collection plan."""
    target: str = Field(..., description="Target hostname or domain")
    ports: Optional[list[int]] = Field(None, description="Target ports")
    probe_protocols: bool = Field(True, description="Probe individual protocol versions")
    test_ciphers: bool = Field(True, description="Test cipher suite details")
    test_alpn: bool = Field(True, description="Test ALPN negotiation")
    test_resumption: bool = Field(True, description="Test session resumption")
    allow_private: bool = Field(False, description="Authorize RFC 1918 targets")


class STARTTLSAPIRequest(BaseModel):
    """Request payload for STARTTLS upgrade test."""
    target: str = Field(..., description="Target host or IP")
    port: int = Field(25, ge=1, le=65535, description="Port number")
    protocol: str = Field("smtp", description="Protocol: smtp, imap, pop3, ftp")
    sni: Optional[str] = Field(None, description="SNI hostname override")


class CompareDossiersAPIRequest(BaseModel):
    """Payload to compare two historical dossiers."""
    baseline: HostTLSDossier
    current: HostTLSDossier


@router.post("/scan", response_model=HostTLSDossier, summary="Execute TLS Intelligence Scan")
async def scan_endpoint(payload: TLSScanAPIRequest):
    """Inspect target endpoints for TLS protocols, ciphers, and certificates."""
    try:
        dossier = await tls_service.inspect_target(
            target=payload.target,
            ports=payload.ports,
            sni_hostname=payload.sni,
            tool=payload.tool,
            allow_private=payload.allow_private,
        )
        return dossier
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"TLS Scan failed: {exc}",
        )


@router.post("/plan", response_model=TLSCollectionPlan, summary="Generate TLS Collection Plan")
def plan_scan(payload: TLSPlanAPIRequest):
    """Generate explainable, budgeted TLS collection plan."""
    try:
        plan = tls_planner.create_plan(
            target=payload.target,
            ports=payload.ports,
            probe_protocols=payload.probe_protocols,
            test_ciphers=payload.test_ciphers,
            test_alpn=payload.test_alpn,
            test_resumption=payload.test_resumption,
            allow_private=payload.allow_private,
        )
        return plan
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve),
        )


@router.post("/starttls", response_model=TLSObservation, summary="Test Protocol STARTTLS Upgrade")
async def test_starttls(payload: STARTTLSAPIRequest):
    """Execute protocol-specific STARTTLS upgrade and return TLS observation."""
    try:
        obs = await tls_service.probe_starttls(
            host=payload.target,
            port=payload.port,
            protocol=payload.protocol,
            sni_hostname=payload.sni,
        )
        return obs
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"STARTTLS test failed: {exc}",
        )


@router.get("/ciphers", response_model=List[TLSCipherSuite], summary="List Cipher Suites")
def list_ciphers(insecure_only: bool = Query(False, description="Filter for weak/insecure ciphers only")):
    """List registered cipher suites in the cryptographic database."""
    ciphers = cipher_registry.list_all()
    if insecure_only:
        ciphers = [c for c in ciphers if c.is_insecure]
    return ciphers


@router.get("/target/{target}", response_model=HostTLSDossier, summary="Get Latest TLS Dossier")
def get_target_dossier(target: str):
    """Retrieve the most recent TLS intelligence dossier for a target."""
    hist = tls_service.get_history(target)
    if not hist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No TLS observations found for target: {target}",
        )
    return hist[-1]


@router.get("/history/{target}", response_model=List[HostTLSDossier], summary="Get Target TLS History")
def get_target_history(target: str):
    """Retrieve all historical TLS intelligence dossiers for a target."""
    return tls_service.get_history(target)


@router.post("/compare", response_model=List[TLSComparison], summary="Compare Historical Dossiers")
def compare_dossiers(payload: CompareDossiersAPIRequest):
    """Compare two dossiers across endpoints to detect temporal configuration drift."""
    return tls_service.compare_dossiers(payload.baseline, payload.current)


@router.get("/tools", summary="List TLS Discovery Adapters")
def list_tools():
    """List available TLS discovery engines, installation status, and readiness."""
    return tls_service.list_tools()
