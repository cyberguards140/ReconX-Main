"""
ReconX Stage 17 — Certificate Intelligence & TLS Discovery REST API Endpoints.
Exposes endpoints for Certificate Transparency (CT) log history, active TLS peer certificate
telemetry, SAN relationship classification, issuer catalog auditing, and configuration drift.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.certificates.models import (
    CertificateAuthoritySignature,
    CertificateDossier,
    CertificateQueryConfig,
    CertificateRecord,
    CTLogEntry,
    SANEntry,
    TLSHandshakeTelemetry,
)
from reconx.core.certificates.service import certificate_service

router = APIRouter(prefix="", tags=["certificates"])


class CertificateAssessAPIRequest(BaseModel):
    """Payload for comprehensive certificate reconnaissance and TLS telemetry assessment."""
    target: str = Field(..., description="Target domain or hostname (e.g. example.com)")
    enable_ct: bool = Field(True, description="Enable public Certificate Transparency log querying")
    include_expired: bool = Field(True, description="Include expired certificates in CT results")
    include_wildcards: bool = Field(True, description="Include wildcard certificate entries")
    enable_tls_probe: bool = Field(True, description="Perform safe, active TLS handshake on target")
    tls_ports: list[int] = Field(default_factory=lambda: [443], description="Target ports for TLS handshake")
    sni_hostname: Optional[str] = Field(None, description="Custom SNI server hostname")
    timeout: float = Field(5.0, ge=0.5, le=30.0, description="Handshake/query timeout in seconds")
    verify_certificates: bool = Field(True, description="Strict TLS certificate validation")
    diagnostic_insecure_mode: bool = Field(False, description="Diagnostic insecure collection mode (default OFF)")
    max_ct_records: int = Field(100, ge=1, le=1000, description="Maximum CT records to retrieve")
    expiry_threshold_days: int = Field(30, ge=1, le=365, description="Expiry monitoring threshold")
    project_id: Optional[str] = Field(None, description="Active project ID for Stage 7 persistence")
    scan_id: Optional[str] = None


@router.get("/overview/{target}", response_model=CertificateDossier)
async def get_overview_endpoint(
    target: str,
    port: int = Query(443, ge=1, le=65535),
    timeout: float = Query(5.0, ge=0.5, le=30.0),
) -> CertificateDossier:
    """Retrieve full certificate intelligence dossier including CT logs, TLS cert, SANs, and findings."""
    config = CertificateQueryConfig(tls_ports=[port], timeout=timeout)
    return await certificate_service.assess_target(target, config=config)


@router.post("/assess", response_model=CertificateDossier)
async def assess_endpoint(
    request: CertificateAssessAPIRequest,
) -> CertificateDossier:
    """Trigger parameterized certificate assessment with full operator controls."""
    config = CertificateQueryConfig(
        enable_ct=request.enable_ct,
        include_expired=request.include_expired,
        include_wildcards=request.include_wildcards,
        enable_tls_probe=request.enable_tls_probe,
        tls_ports=request.tls_ports,
        sni_hostname=request.sni_hostname,
        timeout=request.timeout,
        verify_certificates=request.verify_certificates,
        diagnostic_insecure_mode=request.diagnostic_insecure_mode,
        max_ct_records=request.max_ct_records,
        expiry_threshold_days=request.expiry_threshold_days,
        project_id=request.project_id,
        scan_id=request.scan_id,
    )
    return await certificate_service.assess_target(request.target, config=config)


@router.get("/ct/{domain}", response_model=list[CTLogEntry])
async def get_ct_endpoint(
    domain: str,
    max_records: int = Query(50, ge=1, le=500),
    include_expired: bool = Query(True),
) -> list[CTLogEntry]:
    """Harvest Certificate Transparency log issuance entries for domain."""
    return await certificate_service.ct.search_domain(
        domain,
        include_expired=include_expired,
        max_records=max_records,
    )


@router.get("/tls/{host}", response_model=TLSHandshakeTelemetry)
async def get_tls_endpoint(
    host: str,
    port: int = Query(443, ge=1, le=65535),
    sni: Optional[str] = Query(None),
    timeout: float = Query(5.0, ge=0.5, le=30.0),
) -> TLSHandshakeTelemetry:
    """Execute non-intrusive TLS handshake and return peer certificate metadata."""
    return await certificate_service.tls_collector.probe_endpoint(
        host=host,
        port=port,
        sni_hostname=sni or host,
        timeout=timeout,
    )


@router.get("/san/{domain}", response_model=list[SANEntry])
async def get_san_endpoint(
    domain: str,
    timeout: float = Query(5.0, ge=0.5, le=30.0),
) -> list[SANEntry]:
    """Extract and classify Subject Alternative Names (SANs) from active TLS cert and CT logs."""
    config = CertificateQueryConfig(timeout=timeout)
    dossier = await certificate_service.assess_target(domain, config=config)
    return dossier.discovered_sans


@router.get("/issuers", response_model=list[CertificateAuthoritySignature])
async def list_issuers_endpoint() -> list[CertificateAuthoritySignature]:
    """List recognized Certificate Authority (CA) signatures."""
    return certificate_service.list_cas()


@router.get("/history/{target}", response_model=list[CertificateDossier])
async def get_history_endpoint(target: str) -> list[CertificateDossier]:
    """Retrieve historical certificate snapshots for drift tracking."""
    return certificate_service.history.get_history(target)
