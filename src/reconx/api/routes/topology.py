"""
ReconX Stage 22 — Network Relationship Mapping & Infrastructure Topology REST API.
Provides endpoints for specialized topology views (Domain, Network, Service, Certificate, Cloud, Email),
bounded neighborhood exploration, dependency and SPOF analysis, historical comparisons, and relationship catalog.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.topology.models import (
    InfrastructureDependency,
    TopologyComparison,
    TopologyGraphQuery,
    TopologyView,
    TopologyViewType,
)
from reconx.core.topology.service import topology_service

router = APIRouter(prefix="", tags=["topology"])


class TopologyExtractRequest(BaseModel):
    """Payload to extract topology relationships for a target."""
    target: str = Field(..., description="Target domain, hostname, or IP address")
    subdomains: Optional[List[str]] = Field(None, description="Discovered subdomains")
    dns_records: Optional[List[Dict[str, Any]]] = Field(None, description="DNS records")
    ip_records: Optional[List[Dict[str, Any]]] = Field(None, description="IP/ASN records")
    ports: Optional[List[Dict[str, Any]]] = Field(None, description="Discovered ports")
    services: Optional[List[Dict[str, Any]]] = Field(None, description="Identified services")
    certificates: Optional[List[Dict[str, Any]]] = Field(None, description="Discovered certificates")
    cloud_assets: Optional[List[Dict[str, Any]]] = Field(None, description="Cloud/CDN assets")
    email_data: Optional[Dict[str, Any]] = Field(None, description="Email posture data")
    project_id: str = Field("default", description="Project workspace identifier")


class TopologyCompareRequest(BaseModel):
    """Payload to request historical comparison for a target."""
    target: str = Field(..., description="Target domain or hostname")


@router.get("/view/{target}", response_model=TopologyView)
async def get_topology_view_endpoint(
    target: str,
    view_type: str = Query("full", description="View type: full, domain, network, service, certificate, cloud, email"),
    project_id: str = Query("default", description="Project workspace identifier"),
) -> TopologyView:
    """
    Generate or retrieve a specialized infrastructure topology view for target.
    Perspectives: FULL, DOMAIN, NETWORK, SERVICE, CERTIFICATE, CLOUD, EMAIL.
    """
    try:
        vt = TopologyViewType(view_type.strip().upper())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid view_type '{view_type}'. Valid choices: full, domain, network, service, certificate, cloud, email",
        )

    try:
        view = await topology_service.get_topology_view(
            target=target,
            view_type=vt,
            project_id=project_id,
        )
        return view
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate topology view: {str(e)}",
        )


@router.get("/neighborhood/{seed_id}", response_model=TopologyView)
async def get_neighborhood_endpoint(
    seed_id: str,
    depth: int = Query(2, ge=1, le=5, description="Traversal depth hops (1-5)"),
    direction: str = Query("both", pattern="^(in|out|both)$", description="Traversal direction"),
    max_nodes: int = Query(100, ge=10, le=1000, description="Max nodes in neighborhood"),
    min_confidence: float = Query(0.1, ge=0.0, le=1.0, description="Min edge confidence score"),
    target_hint: Optional[str] = Query(None, description="Target domain or hostname hint"),
) -> TopologyView:
    """Execute bounded BFS traversal around a seed asset."""
    query = TopologyGraphQuery(
        seed_asset=seed_id,
        max_depth=depth,
        direction=direction,
        max_nodes=max_nodes,
        min_confidence=min_confidence,
    )
    try:
        return await topology_service.query_neighborhood(seed_id=seed_id, query=query, target_hint=target_hint)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Neighborhood query failed: {str(e)}",
        )


@router.get("/dependencies/{target}", response_model=List[InfrastructureDependency])
async def get_dependencies_endpoint(
    target: str,
    dep_type: Optional[str] = Query(None, alias="type", description="Filter dependency type: dns, cdn, mail, hosting, certificate"),
) -> List[InfrastructureDependency]:
    """Analyze external architectural dependencies and single points of failure (SPOFs) for target."""
    try:
        return await topology_service.get_dependencies(target=target, filter_type=dep_type)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Dependency analysis failed: {str(e)}",
        )


@router.post("/extract")
async def extract_topology_endpoint(
    payload: TopologyExtractRequest,
) -> Dict[str, Any]:
    """
    Ingest multi-source reconnaissance observations and extract canonical topology nodes and edges.
    """
    extractor = topology_service.extractor
    all_nodes = []
    all_edges = []

    target = payload.target

    # 1. Subdomains
    if payload.subdomains:
        n, e = extractor.extract_from_subdomains(target, payload.subdomains)
        all_nodes.extend(n)
        all_edges.extend(e)

    # 2. DNS
    if payload.dns_records:
        n, e = extractor.extract_from_dns_records(target, payload.dns_records)
        all_nodes.extend(n)
        all_edges.extend(e)

    # 3. Network
    if payload.ip_records:
        for ip_rec in payload.ip_records:
            ip = ip_rec.get("ip", "")
            if ip:
                n, e = extractor.extract_from_network(
                    ip=ip,
                    asn=ip_rec.get("asn"),
                    cidr=ip_rec.get("cidr"),
                    org=ip_rec.get("org"),
                    rdns=ip_rec.get("rdns"),
                )
                all_nodes.extend(n)
                all_edges.extend(e)

    # 4. Ports & Services
    if payload.ports:
        for p in payload.ports:
            n, e = extractor.extract_from_ports_and_services(
                host_or_ip=p.get("host", target),
                port=p.get("port", 80),
                protocol=p.get("protocol", "tcp"),
                service_name=p.get("service"),
                product=p.get("product"),
                version=p.get("version"),
                has_tls=p.get("has_tls", False),
            )
            all_nodes.extend(n)
            all_edges.extend(e)

    # 5. Certificates
    if payload.certificates:
        for c in payload.certificates:
            fp = c.get("sha256", c.get("fingerprint", ""))
            if fp:
                n, e = extractor.extract_from_certificate(
                    endpoint_or_domain=c.get("endpoint", target),
                    sha256_fingerprint=fp,
                    subject_cn=c.get("cn"),
                    sans=c.get("sans", []),
                    issuer_ca=c.get("issuer"),
                )
                all_nodes.extend(n)
                all_edges.extend(e)

    # 6. Cloud Assets
    if payload.cloud_assets:
        for ca in payload.cloud_assets:
            prov = ca.get("provider", "")
            if prov:
                n, e = extractor.extract_from_cloud(
                    asset=ca.get("asset", target),
                    provider_name=prov,
                    service_category=ca.get("category"),
                    is_cdn=ca.get("is_cdn", False),
                    cname_target=ca.get("cname"),
                )
                all_nodes.extend(n)
                all_edges.extend(e)

    # 7. Email
    if payload.email_data:
        ed = payload.email_data
        n, e = extractor.extract_from_email(
            domain=target,
            mx_hosts=ed.get("mx_hosts", []),
            has_spf=ed.get("has_spf", False),
            has_dmarc=ed.get("has_dmarc", False),
            has_dkim=ed.get("has_dkim", False),
            mail_provider=ed.get("mail_provider"),
        )
        all_nodes.extend(n)
        all_edges.extend(e)

    # Deduplicate and store
    merged_n, merged_e = extractor.merge_and_deduplicate(all_nodes, all_edges)
    topology_service.store_topology(target, merged_n, merged_e)

    return {
        "target": target,
        "nodes_extracted": len(merged_n),
        "edges_extracted": len(merged_e),
        "status": "success",
    }


@router.post("/compare", response_model=TopologyComparison)
async def compare_topology_endpoint(
    payload: TopologyCompareRequest,
) -> TopologyComparison:
    """Compare current target topology against previous recorded snapshot."""
    try:
        return topology_service.compare_history(target=payload.target)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Topology comparison failed: {str(e)}",
        )


@router.get("/catalogue")
async def get_catalogue_endpoint() -> List[Dict[str, Any]]:
    """Return authoritative catalog of all supported relationship types and metadata."""
    return topology_service.get_relationship_catalogue()


@router.get("/export/{target}")
async def export_topology_endpoint(
    target: str,
    view_type: str = Query("full", description="View type: full, domain, network, service, certificate, cloud, email"),
) -> Dict[str, Any]:
    """Export complete target topology graph with summary statistics in JSON format."""
    try:
        vt = TopologyViewType(view_type.strip().upper())
    except ValueError:
        vt = TopologyViewType.FULL
    return topology_service.export_topology(target=target, view_type=vt)
