"""
ReconX Stage 9 — Advanced Domain Discovery & Intelligence REST API Routes.
Exposes endpoints for PSL normalization, validation, wildcard DNS detection,
classification, registration intelligence, source profiles, and complete intelligence dossiers.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.domain.classifier import domain_classifier
from reconx.core.domain.models import (
    DomainClassificationResult,
    DomainInfo,
    DomainIntelligenceSnapshot,
    DomainRelationshipRecord,
    DomainValidationResult,
    RegistrationInfo,
    WildcardDetectionResult,
)
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.domain.passive import passive_discovery
from reconx.core.domain.registration import registration_intelligence
from reconx.core.domain.service import domain_intel_service
from reconx.core.domain.validator import domain_validator
from reconx.core.domain.wildcard import wildcard_detector

router = APIRouter(prefix="", tags=["domains"])


class NormalizeRequest(BaseModel):
    target: str = Field(..., description="Domain name, FQDN, or URL to normalize")


class ValidateRequest(BaseModel):
    target: str = Field(..., description="Domain name to validate")
    check_dns: bool = Field(True, description="Whether to perform live DNS resolution")
    timeout: float = Field(3.0, description="Resolution timeout in seconds", ge=0.5, le=30.0)


class WildcardRequest(BaseModel):
    target: str = Field(..., description="Domain zone to probe for wildcard DNS behavior")
    timeout: float = Field(3.0, description="Canary query timeout in seconds", ge=0.5, le=30.0)


class ClassifyRequest(BaseModel):
    target: str = Field(..., description="Domain to classify")
    dns_records: Optional[dict[str, list[str]]] = Field(None, description="Known DNS records")
    cnames: Optional[list[str]] = Field(None, description="Known CNAME records")
    ips: Optional[list[str]] = Field(None, description="Known IP addresses")


class GatherIntelRequest(BaseModel):
    target: str = Field(..., description="Target domain to gather full intelligence for")
    run_passive: bool = Field(True, description="Execute passive OSINT sources")
    run_active: bool = Field(False, description="Execute active candidate probing")
    active_limit: int = Field(30, description="Maximum active candidate probes", ge=1, le=500)
    persist: bool = Field(False, description="Persist snapshot to Stage 7 intelligence database")
    project_id: str = Field("default", description="Project workspace identifier")


@router.post("/normalize", response_model=DomainInfo)
async def normalize_domain(req: NormalizeRequest) -> DomainInfo:
    """Decompose domain using RFC 1035 rules and Public Suffix List boundaries."""
    if not req.target.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target domain cannot be empty",
        )
    return domain_normalizer.normalize(req.target)


@router.post("/validate", response_model=DomainValidationResult)
async def validate_domain(req: ValidateRequest) -> DomainValidationResult:
    """Validate domain syntax, target scope constraints, and live DNS resolvability."""
    if not req.target.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target domain cannot be empty",
        )
    return await domain_validator.validate(
        req.target, check_dns=req.check_dns, timeout=req.timeout
    )


@router.post("/wildcard", response_model=WildcardDetectionResult)
async def detect_wildcard(req: WildcardRequest) -> WildcardDetectionResult:
    """Probe zone with randomized entropy tokens to detect wildcard DNS resolution."""
    if not req.target.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target domain cannot be empty",
        )
    return await wildcard_detector.detect(req.target, timeout=req.timeout)


@router.post("/classify", response_model=DomainClassificationResult)
async def classify_domain(req: ClassifyRequest) -> DomainClassificationResult:
    """Classify domain by structural tier, operational role, and cloud/CDN indicators."""
    if not req.target.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target domain cannot be empty",
        )
    return domain_classifier.classify(
        req.target,
        dns_records=req.dns_records,
        cnames=req.cnames,
        ips=req.ips,
    )


@router.get("/sources", response_model=dict[str, Any])
async def get_source_profiles() -> dict[str, Any]:
    """Retrieve capability profiles and reliability weights of domain intelligence sources."""
    return passive_discovery.SOURCE_PROFILES


@router.post("/intel", response_model=DomainIntelligenceSnapshot)
async def gather_domain_intel(req: GatherIntelRequest) -> DomainIntelligenceSnapshot:
    """Execute complete end-to-end domain discovery, validation, and intelligence cycle."""
    if not req.target.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target domain cannot be empty",
        )

    snapshot = await domain_intel_service.gather_intelligence(
        req.target,
        run_passive=req.run_passive,
        run_active=req.run_active,
        active_limit=req.active_limit,
        project_id=req.project_id,
    )

    if req.persist:
        await domain_intel_service.persist_snapshot(snapshot, project_id=req.project_id)

    return snapshot


@router.get("/{domain_name}", response_model=DomainIntelligenceSnapshot)
async def get_domain_snapshot(
    domain_name: str,
    passive: bool = Query(True, description="Run passive OSINT sources"),
    active: bool = Query(False, description="Run active subdomain probing"),
    project_id: Optional[str] = Query(None, description="Project workspace identifier"),
) -> DomainIntelligenceSnapshot:
    """Fetch complete aggregated intelligence snapshot for a domain."""
    if not domain_name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Domain name cannot be empty",
        )

    return await domain_intel_service.gather_intelligence(
        domain_name,
        run_passive=passive,
        run_active=active,
        project_id=project_id,
    )


@router.get("/{domain_name}/registration", response_model=RegistrationInfo)
async def get_domain_registration(
    domain_name: str,
    refresh: bool = Query(False, description="Bypass cache and force fresh lookup"),
) -> RegistrationInfo:
    """Retrieve RDAP / WHOIS registration metadata for domain."""
    if not domain_name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Domain name cannot be empty",
        )
    return await registration_intelligence.lookup(domain_name, force_refresh=refresh)


@router.get("/{domain_name}/relationships", response_model=list[DomainRelationshipRecord])
async def get_domain_relationships(domain_name: str) -> list[DomainRelationshipRecord]:
    """Retrieve discovered semantic graph relationships for domain."""
    if not domain_name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Domain name cannot be empty",
        )
    snapshot = await domain_intel_service.gather_intelligence(
        domain_name, run_passive=False, run_active=False
    )
    return snapshot.relationships
