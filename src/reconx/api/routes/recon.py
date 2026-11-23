"""ReconX Comprehensive Reconnaissance & Enumeration API Router.

Provides authenticated endpoints for Domain/DNS intelligence, network port enumeration,
HTTP probing, web technology fingerprinting, deep crawling, JavaScript analysis,
content fuzzing, and comprehensive reconnaissance report generation.
Strictly excludes vulnerability scanning and exploitation payloads.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import Project, Target, User
from reconx.core.database.session import get_db
from reconx.core.intelligence.graph import AttackSurfaceGraph
from reconx.core.recon import (
    CrawlerDiscoveryEngine,
    DNSIntelligenceEngine,
    EmailIntelligenceEngine,
    FuzzingEngine,
    JavaScriptIntelligenceEngine,
    NetworkEnumerationEngine,
    ReconnaissanceReportGenerator,
    WebEnumerationEngine,
)
from reconx.core.scope import normalize_target, scope_allows

logger = logging.getLogger("reconx.api.routes.recon")

router = APIRouter(prefix="/recon", tags=["reconnaissance"])


# Request Models
class DNSQueryRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    project_id: str | None = None
    nameservers: list[str] | None = None


class NetworkScanRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    project_id: str | None = None
    ports: list[int] | None = Field(default=None, max_length=1000)
    concurrency: int = Field(default=20, ge=1, le=100)
    timeout: float = Field(default=1.5, ge=0.1, le=3.0)


class WebProbeRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=2048)
    project_id: str | None = None
    timeout: float = Field(default=5.0, ge=1.0, le=30.0)


class CrawlRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=2048)
    project_id: str | None = None
    max_pages: int = Field(default=30, ge=1, le=200)
    max_depth: int = Field(default=2, ge=1, le=5)


class JSAnalyzeRequest(BaseModel):
    urls: list[str] = Field(..., min_length=1)
    project_id: str | None = None


class FuzzRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=2048)
    project_id: str | None = None
    mode: str = Field(default="DIR", pattern="^(DIR|EXT|VHOST|PARAM)$")
    method: str = Field(default="GET", pattern="^(GET|HEAD)$")
    wordlist_name: str | None = None
    custom_words: list[str] | None = None
    extensions: list[str] | None = None
    vhost_domain: str | None = None
    max_words: int = Field(default=50, ge=1, le=1000)


class ReportExportRequest(BaseModel):
    project_id: str | None = None
    target: str = Field(..., min_length=1, max_length=512)
    format: str = Field(default="markdown", pattern="^(markdown|json|csv)$")


class EmailSecurityRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    project_id: str | None = None
    selectors: list[str] | None = None


async def _enforce_scope_boundary(db: AsyncSession, target: str, proj: Project) -> None:
    target_rows = (
        await db.scalars(select(Target).where(Target.project_id == proj.id))
    ).all()
    if not target_rows:
        return

    from reconx.core.scope import NormalizedTarget
    includes: list[NormalizedTarget] = []
    excludes: list[NormalizedTarget] = []

    for rule in target_rows:
        norm_val = rule.normalized_value or rule.target or ""
        t_type = rule.target_type or "domain"
        normalized = NormalizedTarget(norm_val, t_type)
        (includes if rule.in_scope else excludes).append(normalized)

    if includes or excludes:
        norm = normalize_target(target)
        if not scope_allows(norm, includes, excludes):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Target '{target}' is outside project scope boundary",
            )


async def _resolve_project(db: AsyncSession, user: User, project_id: str | None) -> Project:
    if project_id:
        proj = await db.scalar(select(Project).where(Project.id == project_id))
        if not proj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if user.role != "admin" and proj.owner_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
        return proj

    user_proj = await db.scalar(
        select(Project).where(Project.owner_id == user.id).order_by(Project.created_at.desc())
    )
    if not user_proj and user.role == "admin":
        user_proj = await db.scalar(select(Project).order_by(Project.created_at.desc()))
    if not user_proj:
        import uuid
        user_proj = Project(
            id=f"prj_{uuid.uuid4().hex[:12]}",
            name=f"{user.username}'s Recon Workspace",
            slug=f"recon-{uuid.uuid4().hex[:6]}",
            owner_id=user.id,
        )
        db.add(user_proj)
        await db.commit()
        await db.refresh(user_proj)
    return user_proj


# =============================================================================
# 1. DOMAIN & INFRASTRUCTURE INTELLIGENCE
# =============================================================================
@router.post("/dns/enumerate")
async def enumerate_dns(
    payload: DNSQueryRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    """Enumerate comprehensive DNS records and persist infrastructure graph nodes."""
    proj = await _resolve_project(db, user, payload.project_id)
    await _enforce_scope_boundary(db, payload.target, proj)
    records = await DNSIntelligenceEngine.resolve_all_records(
        payload.target, nameservers=payload.nameservers
    )

    # Persist in AttackSurfaceGraph
    graph = AttackSurfaceGraph(db)
    domain_node = await graph.upsert_node(
        project_id=proj.id,
        canonical_id=f"domain:{records['domain']}",
        entity_type="DOMAIN",
        canonical_value=records["domain"],
        confidence_level="CONFIRMED",
        confidence_score=1.0,
        metadata={"dns_summary": records["records"]},
    )

    # Link IP nodes
    for ip in records["ips"]:
        ip_node = await graph.upsert_node(
            project_id=proj.id,
            canonical_id=f"ip:{ip}",
            entity_type="IP",
            canonical_value=ip,
            confidence_level="CONFIRMED",
            confidence_score=1.0,
        )
        await graph.upsert_edge(
            project_id=proj.id,
            source_id=domain_node.id,
            target_id=ip_node.id,
            relationship_type="RESOLVES_TO",
            confidence=0.95,
            source_system="recon_dns",
        )

    await db.commit()
    return records


@router.get("/asn/{ip}")
async def get_asn_info(
    ip: str,
    user: User = Depends(get_current_user),
):
    """Look up ASN and network ownership for an IP address."""
    return await DNSIntelligenceEngine.extract_asn_info(ip)


@router.get("/tls/{host}")
async def get_tls_info(
    host: str,
    port: int = Query(default=443, ge=1, le=65535),
    user: User = Depends(get_current_user),
):
    """Retrieve TLS certificate SANs, issuer, validity, and cipher details."""
    return await DNSIntelligenceEngine.fetch_tls_cert_details(host, port=port)


@router.post("/email/inspect")
async def inspect_email_security(
    payload: EmailSecurityRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    """Inspect email routing topology and DNS controls: MX, SPF, DMARC, and DKIM."""
    proj = await _resolve_project(db, user, payload.project_id)
    await _enforce_scope_boundary(db, payload.target, proj)
    engine = EmailIntelligenceEngine()
    return await engine.analyze_domain(payload.target, selectors=payload.selectors)


@router.get("/email/{domain}")
async def get_email_security(
    domain: str,
    user: User = Depends(get_current_user),
):
    """Query email security controls (MX, SPF, DMARC, DKIM) for a domain."""
    engine = EmailIntelligenceEngine()
    return await engine.analyze_domain(domain)


# =============================================================================
# 2. NETWORK & SERVICE ENUMERATION
# =============================================================================
@router.post("/network/scan")
async def scan_network_services(
    payload: NetworkScanRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    """Scan ports and grab service banners for a target host."""
    proj = await _resolve_project(db, user, payload.project_id)
    await _enforce_scope_boundary(db, payload.target, proj)
    scan_res = await NetworkEnumerationEngine.scan_host_ports(
        payload.target,
        ports=payload.ports,
        concurrency=payload.concurrency,
        timeout=payload.timeout,
    )

    # Persist in AttackSurfaceGraph
    graph = AttackSurfaceGraph(db)
    host_node = await graph.upsert_node(
        project_id=proj.id,
        canonical_id=f"host:{payload.target.lower()}",
        entity_type="HOST",
        canonical_value=payload.target.lower(),
        confidence_level="CONFIRMED",
        confidence_score=1.0,
    )

    for s in scan_res.get("services", []):
        serv_node = await graph.upsert_node(
            project_id=proj.id,
            canonical_id=f"service:{payload.target.lower()}:{s['port']}:{s['service']}",
            entity_type="SERVICE",
            canonical_value=f"{s['service']} ({s['port']}/tcp)",
            confidence_level="CONFIRMED",
            confidence_score=1.0,
            metadata={"port": s["port"], "banner": s.get("banner"), "rtt_ms": s.get("rtt_ms")},
        )
        await graph.upsert_edge(
            project_id=proj.id,
            source_id=host_node.id,
            target_id=serv_node.id,
            relationship_type="RUNS_SERVICE",
            confidence=0.95,
            source_system="recon_network",
        )

    await db.commit()
    return scan_res


# =============================================================================
# 3. HTTP & WEB TECHNOLOGY ENUMERATION
# =============================================================================
@router.post("/web/probe")
async def probe_web_service(
    payload: WebProbeRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    """Deeply inspect web origin, HTTP headers, cookies, tech stack, robots.txt."""
    proj = await _resolve_project(db, user, payload.project_id)
    await _enforce_scope_boundary(db, payload.target, proj)
    probe_engine = WebEnumerationEngine(timeout=payload.timeout)
    probe_res = await probe_engine.probe_url(payload.target)

    # Persist in AttackSurfaceGraph
    graph = AttackSurfaceGraph(db)
    origin = probe_res.get("origin") or payload.target
    origin_node = await graph.upsert_node(
        project_id=proj.id,
        canonical_id=f"web_origin:{origin}",
        entity_type="SERVICE",
        canonical_value=origin,
        confidence_level="CONFIRMED",
        confidence_score=1.0,
        metadata={
            "status_code": probe_res.get("status_code"),
            "title": probe_res.get("title"),
            "content_type": probe_res.get("content_type"),
            "security_headers": probe_res.get("security_headers"),
        },
    )

    # Link fingerprinted technologies
    for tech in probe_res.get("technologies", []):
        tech_node = await graph.upsert_node(
            project_id=proj.id,
            canonical_id=f"technology:{tech['name'].lower().replace(' ', '-')}",
            entity_type="TECHNOLOGY",
            canonical_value=tech["name"],
            confidence_level="HIGH",
            confidence_score=0.9,
            metadata={"category": tech.get("category"), "evidence": tech.get("evidence")},
        )
        await graph.upsert_edge(
            project_id=proj.id,
            source_id=origin_node.id,
            target_id=tech_node.id,
            relationship_type="USES_TECHNOLOGY",
            confidence=0.9,
            source_system="recon_web",
        )

    await db.commit()
    return probe_res


# =============================================================================
# 4. DEEP CRAWLING & ENDPOINT HARVESTING
# =============================================================================
@router.post("/crawl")
async def crawl_target(
    payload: CrawlRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    """Execute depth-bounded web crawl to harvest endpoints, forms, scripts, and API routes."""
    proj = await _resolve_project(db, user, payload.project_id)
    await _enforce_scope_boundary(db, payload.target, proj)
    crawler = CrawlerDiscoveryEngine(max_pages=payload.max_pages, max_depth=payload.max_depth)
    crawl_res = await crawler.crawl(payload.target)

    # Persist endpoints in AttackSurfaceGraph
    graph = AttackSurfaceGraph(db)
    for ep in crawl_res.get("endpoints", []):
        ep_node = await graph.upsert_node(
            project_id=proj.id,
            canonical_id=f"endpoint:{ep['method']}:{ep['path']}",
            entity_type="ENDPOINT",
            canonical_value=f"{ep['method']} {ep['path']}",
            confidence_level="CONFIRMED",
            confidence_score=1.0,
            metadata={"url": ep["url"], "status_code": ep.get("status_code"), "parameters": ep.get("parameters", [])},
        )

    await db.commit()
    return crawl_res


# =============================================================================
# 5. JAVASCRIPT STATIC INTELLIGENCE
# =============================================================================
@router.post("/javascript/analyze")
async def analyze_javascript_bundles(
    payload: JSAnalyzeRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    """Download and analyze JavaScript files for static route strings, parameters, and configs."""
    proj = await _resolve_project(db, user, payload.project_id)
    js_engine = JavaScriptIntelligenceEngine()
    analysis_results = await js_engine.analyze_script_batch(payload.urls)
    return {
        "analyzed_count": len(analysis_results),
        "scripts": analysis_results,
        "note": "All extracted routes and endpoints are strictly classified as UNVERIFIED_STATIC_OBSERVATIONS",
    }


# =============================================================================
# 6. CONTENT, DIRECTORY & VIRTUAL HOST FUZZING
# =============================================================================
@router.post("/fuzz")
async def execute_fuzzing(
    payload: FuzzRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    """Execute directory, extension, parameter, or virtual host fuzzing with wildcard filtering."""
    proj = await _resolve_project(db, user, payload.project_id)
    await _enforce_scope_boundary(db, payload.target, proj)
    fuzzer = FuzzingEngine()
    fuzz_res = await fuzzer.fuzz(
        base_url=payload.target,
        mode=payload.mode,
        method=payload.method,
        wordlist_name=payload.wordlist_name,
        custom_words=payload.custom_words,
        extensions=payload.extensions,
        vhost_domain=payload.vhost_domain,
        max_words=payload.max_words,
    )
    return fuzz_res


# =============================================================================
# 7. COMPREHENSIVE RECONNAISSANCE REPORTING
# =============================================================================
@router.post("/report")
async def generate_recon_report(
    payload: ReportExportRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    """Generate comprehensive multi-domain reconnaissance dossier (JSON, Markdown, CSV)."""
    proj = await _resolve_project(db, user, payload.project_id)
    graph = AttackSurfaceGraph(db)
    graph_data = await graph.get_attack_surface(proj.id, limit=1000)

    # Collate entities by type
    nodes = graph_data.get("nodes", [])
    subdomains = [n for n in nodes if n["entity_type"] in ("SUBDOMAIN", "DOMAIN")]
    ips = [n for n in nodes if n["entity_type"] == "IP"]
    services = [n for n in nodes if n["entity_type"] == "SERVICE"]
    endpoints = [n for n in nodes if n["entity_type"] == "ENDPOINT"]
    technologies = [n for n in nodes if n["entity_type"] == "TECHNOLOGY"]

    report_context = {
        "target": payload.target,
        "project_id": proj.id,
        "subdomains": subdomains,
        "ips": ips,
        "services": services,
        "endpoints": endpoints,
        "technologies": technologies,
        "ports": [],
        "fuzzing_discoveries": [],
    }

    if payload.format == "json":
        content = ReconnaissanceReportGenerator.generate_json_report(report_context)
        media_type = "application/json"
    elif payload.format == "csv":
        content = ReconnaissanceReportGenerator.generate_csv_report(report_context)
        media_type = "text/csv"
    else:
        content = ReconnaissanceReportGenerator.generate_markdown_report(report_context)
        media_type = "text/markdown"

    return {
        "project_id": proj.id,
        "target": payload.target,
        "format": payload.format,
        "media_type": media_type,
        "report": content,
    }
