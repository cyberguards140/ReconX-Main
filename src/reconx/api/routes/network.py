"""
ReconX Stage 14 — Network Intelligence REST API Endpoints.
Exposes routes for IP address inspection, autonomous system details, CIDR block
evaluation, RDAP RIR lookups, and historical network drift tracking.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.network.models import (
    ASNInfo,
    CIDRInfo,
    IPNetworkDossier,
    NetworkChangeRecord,
    NetworkQueryConfig,
    RDAPNetworkInfo,
)
from reconx.core.network.service import network_service

router = APIRouter(prefix="", tags=["network"])


class BulkIPInspectAPIRequest(BaseModel):
    ips: list[str] = Field(..., description="List of IP addresses to inspect")
    concurrency: int = Field(20, ge=1, le=50, description="Concurrent inspection workers")
    enable_rdap: bool = Field(True, description="Enable RDAP RIR registration lookups")
    enable_geo: bool = Field(True, description="Enable geolocation enrichment")
    project_id: Optional[str] = Field(None, description="Optional project ID for pipeline persistence")
    scan_id: Optional[str] = Field(None, description="Optional scan ID")


@router.get("/ip/{ip}", response_model=IPNetworkDossier)
async def inspect_ip_endpoint(
    ip: str,
    enable_rdap: bool = Query(True, description="Include RDAP registration lookups"),
    enable_geo: bool = Query(True, description="Include geolocation enrichment"),
    project_id: Optional[str] = Query(None, description="Optional project ID"),
) -> IPNetworkDossier:
    """Inspect an IP address: returns canonical normalization, ASN, CIDR, provider attribution, and RDAP."""
    clean = (ip or "").strip()
    if not clean:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="IP address cannot be empty")

    cfg = NetworkQueryConfig(
        enable_rdap=enable_rdap,
        enable_geo=enable_geo,
        project_id=project_id,
    )
    dossier = await network_service.inspect_ip(clean, config=cfg)
    return dossier


@router.get("/asn/{asn_num}", response_model=ASNInfo)
async def inspect_asn_endpoint(asn_num: int) -> ASNInfo:
    """Retrieve Autonomous System Number (ASN) details, organization, registry, and announced prefixes."""
    info = await network_service.inspect_asn(asn_num)
    if not info:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"ASN {asn_num} not found")
    return info


@router.get("/cidr/{cidr_prefix:path}", response_model=CIDRInfo)
async def inspect_cidr_endpoint(cidr_prefix: str) -> CIDRInfo:
    """Inspect and calculate CIDR network specifications without expanding large blocks into memory."""
    clean = (cidr_prefix or "").strip()
    info = network_service.inspect_cidr(clean)
    if not info:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid CIDR prefix: {clean}")
    return info


@router.get("/rdap/{ip}", response_model=RDAPNetworkInfo)
async def lookup_rdap_endpoint(ip: str) -> RDAPNetworkInfo:
    """Query authoritative RIR RDAP registration data for an investigated IP."""
    clean = (ip or "").strip()
    info = await network_service.lookup_rdap(clean)
    if not info:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"RDAP data not found or private IP: {clean}")
    return info


@router.post("/bulk", response_model=list[IPNetworkDossier])
async def bulk_inspect_ips_endpoint(req: BulkIPInspectAPIRequest) -> list[IPNetworkDossier]:
    """Execute bounded concurrent network inspection across an IP address list."""
    if not req.ips:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="IP address list cannot be empty")

    cfg = NetworkQueryConfig(
        enable_rdap=req.enable_rdap,
        enable_geo=req.enable_geo,
        project_id=req.project_id,
        scan_id=req.scan_id,
    )
    dossiers = await network_service.bulk_inspect_ips(req.ips, config=cfg, concurrency=req.concurrency)
    return dossiers


@router.get("/changes/{ip}", response_model=list[NetworkChangeRecord])
async def get_network_changes_endpoint(ip: str) -> list[NetworkChangeRecord]:
    """Detect ASN, CIDR, and organization drift for an investigated IP address."""
    clean = (ip or "").strip()
    dossier = await network_service.inspect_ip(clean)
    return dossier.changes
