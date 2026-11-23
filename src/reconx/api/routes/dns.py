"""
ReconX Stage 12 — DNS Record Intelligence & Relationship Analysis REST API Routes.
Exposes endpoints for querying standard and extended DNS records, generating full dossiers,
tracing CNAME chains, inspecting email/DNSSEC/CAA security posture, and comparing resolvers.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.dns.caa import caa_analyzer
from reconx.core.dns.cache import dns_cache
from reconx.core.dns.cname import cname_analyzer
from reconx.core.dns.dnssec import dnssec_analyzer
from reconx.core.dns.email_intel import email_infrastructure_analyzer
from reconx.core.dns.models import (
    CAAIntel,
    CNAMEChain,
    DNSDossier,
    DNSQueryConfig,
    DNSRecordType,
    DNSSECIntel,
    EmailInfrastructureIntel,
    NormalizedDNSRecord,
    ResolverComparison,
    ResolverHealth,
    ReverseDNSIntel,
)
from reconx.core.dns.resolvers import resolver_manager
from reconx.core.dns.reverse import reverse_dns_analyzer
from reconx.core.dns.service import dns_intelligence_service

router = APIRouter(prefix="", tags=["dns"])


class DNSQueryRequest(BaseModel):
    domain: str = Field(..., description="Target domain or hostname")
    record_types: Optional[list[str]] = Field(None, description="List of record types to query (A, AAAA, MX, NS, etc.)")
    resolvers: Optional[list[str]] = Field(None, description="List of resolver IPs")
    timeout: float = Field(3.0, ge=0.5, le=30.0, description="Query timeout in seconds")
    use_cache: bool = Field(True, description="Enable in-memory TTL caching")


class DNSDossierRequest(BaseModel):
    domain: str = Field(..., description="Target domain for full reconnaissance dossier")
    resolvers: Optional[list[str]] = Field(None, description="Custom resolver IPs")
    timeout: float = Field(3.0, ge=0.5, le=30.0, description="Query timeout in seconds")
    persist: bool = Field(False, description="Persist findings to Stage 7 intelligence graph")
    project_id: str = Field("default-project", description="Workspace project ID")


class ResolverComparisonRequest(BaseModel):
    domain: str = Field(..., description="Target domain to compare across resolvers")
    record_type: str = Field("A", description="Record type to compare")
    resolvers: Optional[list[str]] = Field(None, description="Resolver IPs to evaluate")


@router.post("/query", response_model=list[NormalizedDNSRecord])
async def query_dns_records(req: DNSQueryRequest) -> list[NormalizedDNSRecord]:
    """Query specific or standard DNS record types for a domain."""
    if not req.domain.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Domain cannot be empty")

    r_types = None
    if req.record_types:
        r_types = []
        for t in req.record_types:
            try:
                r_types.append(DNSRecordType.from_str(t))
            except ValueError:
                pass

    cfg = DNSQueryConfig(
        resolvers=req.resolvers or [],
        timeout=req.timeout,
        use_cache=req.use_cache,
    )

    try:
        return await dns_intelligence_service.query_records(
            domain=req.domain.strip(),
            record_types=r_types,
            config=cfg,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"DNS query failed: {str(exc)}",
        )


@router.post("/dossier", response_model=DNSDossier)
async def get_dns_dossier(req: DNSDossierRequest) -> DNSDossier:
    """Generate comprehensive DNS intelligence dossier including topology and security postures."""
    if not req.domain.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Domain cannot be empty")

    cfg = DNSQueryConfig(resolvers=req.resolvers or [], timeout=req.timeout)

    try:
        return await dns_intelligence_service.get_dns_dossier(
            domain=req.domain.strip(),
            config=cfg,
            persist=req.persist,
            project_id=req.project_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Dossier generation failed: {str(exc)}",
        )


@router.get("/resolvers", response_model=dict[str, Any])
async def list_resolvers(
    check_health: bool = Query(False, description="Run live latency and availability diagnostics"),
) -> dict[str, Any]:
    """List system and public DNS resolvers with optional live health diagnostics."""
    system_res = resolver_manager.get_system_resolvers()
    public_res = resolver_manager.DEFAULT_PUBLIC_RESOLVERS
    all_res = list(dict.fromkeys(system_res + public_res))

    health_profiles = None
    if check_health:
        tasks = [resolver_manager.check_resolver_health(r) for r in all_res]
        health_profiles = await asyncio.gather(*tasks)

    return {
        "system_resolvers": system_res,
        "public_resolvers": public_res,
        "health_diagnostics": [h.model_dump() for h in health_profiles] if health_profiles else None,
    }


@router.get("/cname/{hostname}", response_model=CNAMEChain)
async def trace_cname_chain(
    hostname: str,
    max_depth: int = Query(10, ge=1, le=20, description="Max redirection hops"),
) -> CNAMEChain:
    """Trace CNAME redirection hierarchy, detect loops, and resolve final canonical IPs."""
    if not hostname.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Hostname cannot be empty")

    try:
        return await cname_analyzer.trace_chain(hostname=hostname.strip())
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"CNAME trace failed: {str(exc)}",
        )


@router.get("/reverse/{ip}", response_model=ReverseDNSIntel)
async def reverse_lookup(
    ip: str,
    verify_forward: bool = Query(True, description="Perform Forward-Confirmed reverse verification"),
) -> ReverseDNSIntel:
    """Perform scoped reverse DNS (PTR) lookup for IPv4 or IPv6."""
    if not ip.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="IP address cannot be empty")

    try:
        return await reverse_dns_analyzer.lookup(ip_str=ip.strip(), verify_forward=verify_forward)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Reverse lookup failed: {str(exc)}",
        )


@router.get("/email/{domain}", response_model=EmailInfrastructureIntel)
async def get_email_infrastructure(domain: str) -> EmailInfrastructureIntel:
    """Analyze mail routing, SPF, DMARC, and MTA-STS configurations."""
    if not domain.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Domain cannot be empty")

    try:
        return await email_infrastructure_analyzer.analyze(domain=domain.strip())
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Email infrastructure analysis failed: {str(exc)}",
        )


@router.get("/dnssec/{domain}", response_model=DNSSECIntel)
async def get_dnssec_posture(domain: str) -> DNSSECIntel:
    """Inspect DNSSEC cryptographic records (DNSKEY, DS, RRSIG, NSEC)."""
    if not domain.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Domain cannot be empty")

    try:
        return await dnssec_analyzer.analyze(domain=domain.strip())
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"DNSSEC analysis failed: {str(exc)}",
        )


@router.get("/caa/{domain}", response_model=CAAIntel)
async def get_caa_policy(domain: str) -> CAAIntel:
    """Inspect Certification Authority Authorization (CAA) records."""
    if not domain.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Domain cannot be empty")

    try:
        return await caa_analyzer.analyze(domain=domain.strip())
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"CAA analysis failed: {str(exc)}",
        )


@router.post("/compare", response_model=ResolverComparison)
async def compare_resolvers(req: ResolverComparisonRequest) -> ResolverComparison:
    """Compare DNS answers and TTLs across multiple resolvers."""
    if not req.domain.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Domain cannot be empty")

    try:
        rtype = DNSRecordType.from_str(req.record_type)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    try:
        return await resolver_manager.compare_resolvers(
            target=req.domain.strip(),
            record_type=rtype,
            resolvers=req.resolvers,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Resolver comparison failed: {str(exc)}",
        )


@router.get("/cache/stats")
async def get_cache_stats() -> dict[str, int]:
    """Retrieve DNS in-memory cache statistics."""
    return dns_cache.get_stats()


@router.post("/cache/clear")
async def clear_cache(domain: Optional[str] = Query(None, description="Optional domain to invalidate")) -> dict[str, Any]:
    """Invalidate entries from DNS in-memory cache."""
    cleared = dns_cache.invalidate(domain)
    return {"status": "success", "invalidated_count": cleared}


# ============================================================================
# STAGE 13 ENDPOINTS: ADVANCED RESOLUTION, VALIDATION & BULK OPERATIONS
# ============================================================================

class ResolveHostnameAPIRequest(BaseModel):
    hostname: str = Field(..., description="Target hostname to validate and resolve")
    record_types: Optional[list[str]] = Field(None, description="List of record types to query")
    resolvers: Optional[list[str]] = Field(None, description="Custom resolver IPs")
    policy: str = Field("SYSTEM_DEFAULT", description="Resolver policy")
    timeout: float = Field(3.0, ge=0.5, le=30.0)
    retries: int = Field(2, ge=0, le=5)
    follow_cnames: bool = Field(True, description="Recursively follow CNAME aliases")
    check_wildcards: bool = Field(True, description="Enable wildcard detection and false-positive suppression")
    authorized_roots: Optional[list[str]] = Field(None, description="Authorized target domain roots")
    project_id: Optional[str] = Field(None, description="Optional project ID for pipeline persistence")
    scan_id: Optional[str] = Field(None, description="Optional scan ID")


class BulkResolutionAPIRequest(BaseModel):
    targets: list[str] = Field(..., description="List of hostnames to resolve")
    record_types: Optional[list[str]] = Field(None, description="Record types to query")
    resolvers: Optional[list[str]] = Field(None, description="Custom resolver IPs")
    policy: str = Field("ROUND_ROBIN", description="Resolver policy")
    concurrency: int = Field(20, ge=1, le=100)
    rate_limit_qps: float = Field(50.0, ge=1.0, le=500.0)
    timeout: float = Field(3.0, ge=0.5, le=30.0)
    retries: int = Field(2, ge=0, le=5)
    follow_cnames: bool = Field(True)
    check_wildcards: bool = Field(True)
    authorized_roots: Optional[list[str]] = Field(None)
    project_id: Optional[str] = Field(None)
    scan_id: Optional[str] = Field(None)


@router.post("/resolve")
async def resolve_hostname_endpoint(req: ResolveHostnameAPIRequest) -> dict[str, Any]:
    """Resolve and thoroughly validate a target hostname with IPv4/IPv6 classification and confidence scoring."""
    from reconx.core.dns.coordinator import dns_coordinator
    from reconx.core.dns.models import ResolverSelectionPolicy

    r_types = None
    if req.record_types:
        r_types = []
        for t in req.record_types:
            try:
                r_types.append(DNSRecordType.from_str(t))
            except ValueError:
                pass

    try:
        pol = ResolverSelectionPolicy(req.policy.upper())
    except ValueError:
        pol = ResolverSelectionPolicy.SYSTEM_DEFAULT

    result = await dns_coordinator.resolve_hostname(
        hostname=req.hostname,
        record_types=r_types,
        resolvers=req.resolvers,
        policy=pol,
        timeout=req.timeout,
        retries=req.retries,
        follow_cnames=req.follow_cnames,
        check_wildcard=req.check_wildcards,
        authorized_roots=req.authorized_roots,
        project_id=req.project_id,
        scan_id=req.scan_id,
    )
    return result.model_dump(mode="json")


@router.post("/bulk")
async def bulk_resolve_endpoint(req: BulkResolutionAPIRequest) -> dict[str, Any]:
    """Execute bounded, rate-controlled bulk resolution across target hostnames."""
    from reconx.core.dns.coordinator import dns_coordinator
    from reconx.core.dns.models import BulkResolutionConfig, ResolverSelectionPolicy

    r_types = [DNSRecordType.A, DNSRecordType.AAAA, DNSRecordType.CNAME]
    if req.record_types:
        r_types = []
        for t in req.record_types:
            try:
                r_types.append(DNSRecordType.from_str(t))
            except ValueError:
                pass

    try:
        pol = ResolverSelectionPolicy(req.policy.upper())
    except ValueError:
        pol = ResolverSelectionPolicy.ROUND_ROBIN

    cfg = BulkResolutionConfig(
        targets=req.targets,
        record_types=r_types,
        resolvers=req.resolvers or [],
        policy=pol,
        concurrency=req.concurrency,
        rate_limit_qps=req.rate_limit_qps,
        timeout=req.timeout,
        retries=req.retries,
        follow_cnames=req.follow_cnames,
        check_wildcards=req.check_wildcards,
        authorized_roots=req.authorized_roots or [],
        project_id=req.project_id,
        scan_id=req.scan_id,
    )

    results, summary = await dns_coordinator.bulk_resolve(cfg)
    return {
        "summary": summary.model_dump(mode="json"),
        "results": [r.model_dump(mode="json") for r in results],
    }


@router.get("/changes/{hostname}")
async def get_target_changes(hostname: str) -> dict[str, Any]:
    """Detect DNS additions, removals, and modifications compared to historical observations."""
    from reconx.core.dns.coordinator import dns_coordinator

    res = await dns_coordinator.resolve_hostname(hostname=hostname)
    current_recs = []
    for resp in res.responses.values():
        current_recs.extend(resp.records)

    diff = await dns_coordinator.detect_changes_for_target(hostname, current_recs)
    return diff.model_dump(mode="json")


@router.get("/resolvers/metrics")
async def get_resolver_metrics() -> list[dict[str, Any]]:
    """Retrieve performance, latency, and health metrics for active resolvers."""
    from reconx.core.dns.resolver_pool import resolver_selection_manager
    metrics = resolver_selection_manager.get_all_metrics()
    return [m.model_dump(mode="json") for m in metrics]

