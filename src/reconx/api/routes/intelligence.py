import json
import logging
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.api.dependencies import get_current_user
from reconx.core.database.models import Project, User
from reconx.core.database.session import get_db
from reconx.core.intelligence.correlator import ReconCorrelator
from reconx.core.intelligence.graph import AttackSurfaceGraph
from reconx.core.intelligence.historical import HistoricalIntelligenceEngine
from reconx.core.intelligence.models import (
    AttackSurfaceEdge,
    AttackSurfaceEvidenceLink,
    AttackSurfaceNode,
    AttackSurfaceSnapshot,
)

logger = logging.getLogger("reconx.api.routes.intelligence")

router = APIRouter(prefix="/intelligence", tags=["intelligence"])


async def _resolve_project_id(
    db: AsyncSession,
    current_user: User,
    project_id: str | None = None,
) -> str:
    """Ensure valid, authorized project_id for current user."""
    if project_id:
        proj = await db.scalar(select(Project).where(Project.id == project_id))
        if not proj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if current_user.role != "admin" and proj.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to project")
        return project_id

    # Auto-resolve to default user project
    user_proj = await db.scalar(
        select(Project).where(Project.owner_id == current_user.id).order_by(Project.created_at.desc())
    )
    if user_proj:
        return user_proj.id

    # Fallback to any existing project or create sandbox
    first_proj = await db.scalar(select(Project).order_by(Project.created_at.desc()))
    if first_proj:
        return first_proj.id

    new_proj = Project(name="Default Workspace", owner_id=current_user.id)
    db.add(new_proj)
    await db.commit()
    await db.refresh(new_proj)
    return new_proj.id


# =============================================================================
# 1. ATTACK SURFACE OVERVIEW
# =============================================================================
@router.get("/overview")
async def get_overview(
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve high-level attack surface intelligence metrics."""
    pid = await _resolve_project_id(db, current_user, project_id)
    graph = AttackSurfaceGraph(db)
    surface = await graph.get_attack_surface(pid, limit=1000)

    type_counts = surface.get("type_counts", {})
    return {
        "project_id": pid,
        "total_nodes": surface["nodes_count"],
        "total_edges": surface["edges_count"],
        "metrics": {
            "domains": type_counts.get("DOMAIN", 0),
            "subdomains": type_counts.get("SUBDOMAIN", 0),
            "ips": type_counts.get("IP", 0),
            "hosts": type_counts.get("HOST", 0),
            "services": type_counts.get("SERVICE", 0),
            "endpoints": type_counts.get("ENDPOINT", 0),
            "technologies": type_counts.get("TECHNOLOGY", 0),
            "findings": type_counts.get("FINDING", 0),
        },
    }


# =============================================================================
# 2. ATTACK SURFACE GRAPH
# =============================================================================
@router.get("/graph")
async def get_graph(
    project_id: str | None = None,
    entity_type: str | None = None,
    limit: int = Query(500, ge=1, le=2000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Fetch nodes and edges for the interactive attack-surface graph visualizer."""
    pid = await _resolve_project_id(db, current_user, project_id)
    graph = AttackSurfaceGraph(db)
    return await graph.get_attack_surface(pid, entity_type=entity_type, limit=limit)


@router.get("/graph/neighborhood/{node_id}")
async def get_node_neighborhood(
    node_id: str,
    project_id: str | None = None,
    max_depth: int = Query(2, ge=1, le=4),
    direction: str = Query("both", pattern="^(in|out|both)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Fetch local neighborhood subgraph surrounding a specific node."""
    pid = await _resolve_project_id(db, current_user, project_id)
    graph = AttackSurfaceGraph(db)
    return await graph.get_neighborhood(
        project_id=pid,
        seed_node_id=node_id,
        max_depth=max_depth,
        direction=direction,
    )


# =============================================================================
# 3. ASSET EXPLORER
# =============================================================================
@router.get("/assets")
async def get_assets(
    project_id: str | None = None,
    asset_type: str | None = None,
    limit: int = Query(200, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Searchable asset inventory with confidence, first/last seen, and provenance."""
    pid = await _resolve_project_id(db, current_user, project_id)
    query = select(AttackSurfaceNode).where(AttackSurfaceNode.project_id == pid)
    if asset_type:
        query = query.where(AttackSurfaceNode.entity_type == asset_type.upper())
    else:
        query = query.where(
            AttackSurfaceNode.entity_type.in_(["DOMAIN", "SUBDOMAIN", "IP", "HOST"])
        )
    query = query.order_by(desc(AttackSurfaceNode.last_seen)).limit(limit)

    res = await db.execute(query)
    nodes = res.scalars().all()
    return [
        {
            "id": n.id,
            "canonical_id": n.canonical_id,
            "entity_type": n.entity_type,
            "value": n.canonical_value,
            "confidence_level": n.confidence_level,
            "confidence_score": n.confidence_score,
            "scope": n.scope,
            "first_seen": n.first_seen.isoformat() if n.first_seen else None,
            "last_seen": n.last_seen.isoformat() if n.last_seen else None,
            "metadata": json.loads(n.metadata_json) if n.metadata_json else {},
        }
        for n in nodes
    ]


# =============================================================================
# 4. ENDPOINT INTELLIGENCE
# =============================================================================
@router.get("/endpoints")
async def get_endpoints(
    project_id: str | None = None,
    limit: int = Query(200, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve discovered endpoints grouped with parameters, methods, and discovery sources."""
    pid = await _resolve_project_id(db, current_user, project_id)
    stmt = (
        select(AttackSurfaceNode)
        .where(
            AttackSurfaceNode.project_id == pid,
            AttackSurfaceNode.entity_type == "ENDPOINT",
        )
        .order_by(desc(AttackSurfaceNode.last_seen))
        .limit(limit)
    )
    res = await db.execute(stmt)
    nodes = res.scalars().all()

    endpoints = []
    for n in nodes:
        meta = json.loads(n.metadata_json) if n.metadata_json else {}
        endpoints.append(
            {
                "id": n.id,
                "url": n.canonical_value,
                "method": meta.get("method", "GET"),
                "path": meta.get("path", "/"),
                "parameters": meta.get("parameters", []),
                "status_code": meta.get("status_code"),
                "source_tool": meta.get("source_tool", "unknown"),
                "confidence": n.confidence_level,
                "last_seen": n.last_seen.isoformat() if n.last_seen else None,
            }
        )
    return endpoints


# =============================================================================
# 5. TECHNOLOGY INTELLIGENCE
# =============================================================================
@router.get("/technologies")
async def get_technologies(
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve fingerprinted technologies, server banners, and host distribution."""
    pid = await _resolve_project_id(db, current_user, project_id)
    stmt = (
        select(AttackSurfaceNode)
        .where(
            AttackSurfaceNode.project_id == pid,
            AttackSurfaceNode.entity_type == "TECHNOLOGY",
        )
        .order_by(AttackSurfaceNode.canonical_value)
    )
    res = await db.execute(stmt)
    tech_nodes = res.scalars().all()

    items = []
    for t in tech_nodes:
        meta = json.loads(t.metadata_json) if t.metadata_json else {}
        items.append(
            {
                "id": t.id,
                "name": meta.get("name", t.canonical_value),
                "version": meta.get("version"),
                "full_name": t.canonical_value,
                "confidence": t.confidence_level,
                "confidence_score": t.confidence_score,
                "first_seen": t.first_seen.isoformat() if t.first_seen else None,
            }
        )
    return items


# =============================================================================
# 6. FINDING CORRELATION
# =============================================================================
@router.get("/findings")
async def get_correlated_findings(
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve correlated vulnerability findings with affected assets and evidence citations."""
    pid = await _resolve_project_id(db, current_user, project_id)
    stmt = (
        select(AttackSurfaceNode)
        .where(
            AttackSurfaceNode.project_id == pid,
            AttackSurfaceNode.entity_type == "FINDING",
        )
        .order_by(desc(AttackSurfaceNode.first_seen))
    )
    res = await db.execute(stmt)
    findings = res.scalars().all()

    results = []
    for f in findings:
        meta = json.loads(f.metadata_json) if f.metadata_json else {}
        results.append(
            {
                "id": f.id,
                "title": meta.get("title", f.canonical_value),
                "severity": meta.get("severity", "info"),
                "template_id": meta.get("template_id"),
                "matched_at": meta.get("matched_at"),
                "curl_command": meta.get("curl_command"),
                "source_tool": meta.get("source_tool", "nuclei"),
                "confidence": f.confidence_level,
                "first_seen": f.first_seen.isoformat() if f.first_seen else None,
            }
        )
    return results


# =============================================================================
# 7. HISTORICAL TIMELINE & SNAPSHOTS
# =============================================================================
class CreateSnapshotRequest(BaseModel):
    project_id: str | None = None
    label: str | None = None


@router.post("/snapshots")
async def create_snapshot(
    payload: CreateSnapshotRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Capture an immutable point-in-time snapshot of the attack surface graph."""
    pid = await _resolve_project_id(db, current_user, payload.project_id)
    engine = HistoricalIntelligenceEngine(db)
    snap = await engine.create_snapshot(pid, label=payload.label)
    return {
        "id": snap.id,
        "project_id": snap.project_id,
        "label": snap.label,
        "nodes_count": snap.nodes_count,
        "edges_count": snap.edges_count,
        "created_at": snap.created_at.isoformat() if snap.created_at else None,
    }


@router.get("/snapshots")
async def list_snapshots(
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List historical snapshots for a project."""
    pid = await _resolve_project_id(db, current_user, project_id)
    engine = HistoricalIntelligenceEngine(db)
    return await engine.list_snapshots(pid)


@router.get("/diff")
async def diff_snapshots(
    base_snapshot_id: str,
    compare_snapshot_id: str,
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compare two historical snapshots to analyze asset evolution and findings delta."""
    pid = await _resolve_project_id(db, current_user, project_id)
    engine = HistoricalIntelligenceEngine(db)
    try:
        return await engine.compare_snapshots(pid, base_snapshot_id, compare_snapshot_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/timeline")
async def get_timeline(
    project_id: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Chronological stream of asset discovery, port opening, and security events."""
    pid = await _resolve_project_id(db, current_user, project_id)
    engine = HistoricalIntelligenceEngine(db)
    return await engine.get_project_timeline(pid, limit=limit)


# =============================================================================
# 8. ON-DEMAND CORRELATION TRIGGER
# =============================================================================
class CorrelateRequest(BaseModel):
    project_id: str | None = None
    tool_id: str
    target: str
    raw_output: str


@router.post("/correlate")
async def trigger_correlation(
    payload: CorrelateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Directly ingest and correlate external or stored tool output."""
    pid = await _resolve_project_id(db, current_user, payload.project_id)
    correlator = ReconCorrelator(db)
    stats = await correlator.ingest_tool_execution(
        project_id=pid,
        tool_id=payload.tool_id,
        target=payload.target,
        stdout=payload.raw_output,
    )
    return {"status": "SUCCESS", "stats": stats}
