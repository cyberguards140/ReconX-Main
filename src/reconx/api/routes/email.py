"""
ReconX Stage 16 — Email Infrastructure Intelligence REST API Endpoints.
Exposes endpoints for MX routing topology, SPF lookup limits, DMARC alignment,
DKIM selector probing, MTA-STS/TLS-RPT policies, mail provider signatures,
security posture scores, and configuration drift history.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.email.models import (
    DKIMKeyInfo,
    DMARCPolicyInfo,
    EmailInfrastructureDossier,
    EmailPostureSummary,
    EmailQueryConfig,
    MailProviderSignature,
    MTASTSPolicyInfo,
    MXHostInfo,
    SPFPolicyInfo,
    TLSRPTReportInfo,
)
from reconx.core.email.service import email_intelligence_service

router = APIRouter(prefix="", tags=["email"])


class EmailAssessAPIRequest(BaseModel):
    """Payload for comprehensive email infrastructure assessment."""
    domain: str = Field(..., description="Target domain name (e.g. example.com)")
    nameservers: Optional[list[str]] = Field(None, description="Custom DNS nameservers")
    timeout: float = Field(3.0, ge=0.5, le=30.0, description="DNS resolution timeout in seconds")
    enable_spf_recursion: bool = Field(True, description="Follow SPF includes to audit 10-lookup limit")
    max_spf_depth: int = Field(5, ge=1, le=10, description="Max SPF include traversal depth")
    enable_dkim_discovery: bool = Field(True, description="Probe common DKIM selectors")
    max_dkim_selectors: int = Field(25, ge=1, le=100, description="Maximum selectors to test")
    custom_dkim_selectors: Optional[list[str]] = Field(None, description="Custom selector candidates")
    enable_mta_sts_fetch: bool = Field(True, description="Fetch HTTPS mta-sts.txt policy file")
    enable_smtp_probe: bool = Field(False, description="Minimal opt-in STARTTLS handshake probe (default OFF)")
    smtp_ports: list[int] = Field(default_factory=lambda: [25], description="Target SMTP ports for opt-in probe")
    smtp_banner_collection: bool = Field(False, description="Collect SMTP server greeting banner")
    project_id: Optional[str] = Field(None, description="Active project ID for Stage 7 persistence")
    scan_id: Optional[str] = None


@router.get("/overview/{domain}", response_model=EmailInfrastructureDossier)
async def get_overview_endpoint(
    domain: str,
    timeout: float = Query(3.0, ge=0.5, le=30.0),
) -> EmailInfrastructureDossier:
    """Retrieve full email reconnaissance dossier including posture score and security findings."""
    config = EmailQueryConfig(timeout=timeout)
    return await email_intelligence_service.assess_domain(domain, config=config)


@router.post("/assess", response_model=EmailInfrastructureDossier)
async def assess_domain_endpoint(
    request: EmailAssessAPIRequest,
) -> EmailInfrastructureDossier:
    """Trigger full email reconnaissance assessment with fine-grained query controls."""
    config = EmailQueryConfig(
        nameservers=request.nameservers,
        timeout=request.timeout,
        enable_spf_recursion=request.enable_spf_recursion,
        max_spf_depth=request.max_spf_depth,
        enable_dkim_discovery=request.enable_dkim_discovery,
        max_dkim_selectors=request.max_dkim_selectors,
        custom_dkim_selectors=request.custom_dkim_selectors,
        enable_mta_sts_fetch=request.enable_mta_sts_fetch,
        enable_smtp_probe=request.enable_smtp_probe,
        smtp_ports=request.smtp_ports,
        smtp_banner_collection=request.smtp_banner_collection,
        project_id=request.project_id,
        scan_id=request.scan_id,
    )
    return await email_intelligence_service.assess_domain(request.domain, config=config)


@router.get("/mx/{domain}", response_model=list[MXHostInfo])
async def get_mx_endpoint(
    domain: str,
    timeout: float = Query(3.0, ge=0.5, le=30.0),
) -> list[MXHostInfo]:
    """Inspect mail exchange routing topology, preferences, IP endpoints, and provider attribution."""
    return await email_intelligence_service.mx_analyzer.analyze(domain)


@router.get("/spf/{domain}", response_model=SPFPolicyInfo)
async def get_spf_endpoint(
    domain: str,
    recurse: bool = Query(True, description="Follow includes for recursive lookup limit counting"),
    timeout: float = Query(3.0, ge=0.5, le=30.0),
) -> SPFPolicyInfo:
    """Audit SPF policy record, mechanism breakdown, and 10-DNS-lookup limits (RFC 7208)."""
    return await email_intelligence_service.spf_evaluator.analyze(domain, enable_recursion=recurse)


@router.get("/dmarc/{domain}", response_model=DMARCPolicyInfo)
async def get_dmarc_endpoint(
    domain: str,
    check_auth: bool = Query(True, description="Verify external report authorization (RFC 7489 7.1)"),
    timeout: float = Query(3.0, ge=0.5, le=30.0),
) -> DMARCPolicyInfo:
    """Audit DMARC policy tags, alignment modes, and reporting URIs (RFC 7489)."""
    return await email_intelligence_service.dmarc_evaluator.analyze(domain, check_external_auth=check_auth)


@router.get("/dkim/{domain}", response_model=list[DKIMKeyInfo])
async def get_dkim_endpoint(
    domain: str,
    selectors: Optional[str] = Query(None, description="Comma-separated selectors to test"),
    timeout: float = Query(3.0, ge=0.5, le=30.0),
) -> list[DKIMKeyInfo]:
    """Probe candidate DKIM selectors, decode public keys, and inspect key bit sizes."""
    sel_list = [s.strip() for s in selectors.split(",") if s.strip()] if selectors else None
    return await email_intelligence_service.dkim_engine.discover_selectors(domain, selectors=sel_list)


@router.get("/mta-sts/{domain}", response_model=MTASTSPolicyInfo)
async def get_mta_sts_endpoint(
    domain: str,
    fetch_policy: bool = Query(True, description="Retrieve HTTPS policy file"),
    timeout: float = Query(3.0, ge=0.5, le=30.0),
) -> MTASTSPolicyInfo:
    """Audit MTA-STS transport security DNS record and well-known HTTPS policy document."""
    return await email_intelligence_service.mta_sts_engine.analyze_mta_sts(domain, fetch_policy=fetch_policy)


@router.get("/tls-rpt/{domain}", response_model=TLSRPTReportInfo)
async def get_tls_rpt_endpoint(
    domain: str,
    timeout: float = Query(3.0, ge=0.5, le=30.0),
) -> TLSRPTReportInfo:
    """Audit SMTP TLS Reporting (RFC 8460) DNS records and reporting endpoints."""
    return await email_intelligence_service.mta_sts_engine.analyze_tls_rpt(domain)


@router.get("/posture/{domain}", response_model=EmailPostureSummary)
async def get_posture_endpoint(
    domain: str,
    timeout: float = Query(3.0, ge=0.5, le=30.0),
) -> EmailPostureSummary:
    """Get summarized security posture score (0-100) and defense readiness status."""
    config = EmailQueryConfig(timeout=timeout)
    dossier = await email_intelligence_service.assess_domain(domain, config=config)
    return dossier.posture_summary


@router.get("/providers", response_model=list[MailProviderSignature])
async def list_providers_endpoint() -> list[MailProviderSignature]:
    """List recognized mail service, gateway, and security filter providers."""
    return email_intelligence_service.provider_catalog.list_signatures()


@router.get("/history/{domain}", response_model=list[EmailInfrastructureDossier])
async def get_history_endpoint(domain: str) -> list[EmailInfrastructureDossier]:
    """Retrieve historical email infrastructure snapshots for drift analysis."""
    return email_intelligence_service.history_mgr.get_history(domain)
