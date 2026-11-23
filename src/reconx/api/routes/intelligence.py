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
    UnifiedObservationRecord,
    UnifiedProvenanceRecord,
)
from reconx.core.intelligence.enums import (
    AssetStatus,
    AssetType,
    ConfidenceLevel,
    ObservationType,
    RelationshipType,
)
from reconx.core.intelligence.history import TemporalIntelligenceEngine
from reconx.core.intelligence.pipeline import IngestionRequest, UnifiedIngestionPipeline
from reconx.core.intelligence.query import IntelligenceQueryService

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


# =============================================================================
# 9. STAGE 7 UNIFIED INTELLIGENCE, PROVENANCE & GRAPH SERVICES
# =============================================================================
@router.get("/types")
async def get_intelligence_types():
    """Retrieve canonical registries for asset types, observation types, relationship types, and statuses."""
    return {
        "asset_types": [e.value for e in AssetType],
        "observation_types": [e.value for e in ObservationType],
        "relationship_types": [e.value for e in RelationshipType],
        "asset_statuses": [e.value for e in AssetStatus],
        "confidence_levels": [e.value for e in ConfidenceLevel],
    }


@router.get("/observations")
async def get_observations(
    project_id: str | None = None,
    asset_id: str | None = None,
    canonical_id: str | None = None,
    observation_type: str | None = None,
    source_tool_id: str | None = None,
    execution_id: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve unified, time-aware observations with filtering."""
    pid = await _resolve_project_id(db, current_user, project_id)
    service = IntelligenceQueryService(db)
    return await service.query_observations(
        project_id=pid,
        asset_id=asset_id,
        canonical_id=canonical_id,
        observation_type=observation_type,
        source_tool_id=source_tool_id,
        execution_id=execution_id,
        limit=limit,
        offset=offset,
    )


@router.get("/provenance")
async def get_provenance(
    project_id: str | None = None,
    observation_id: str | None = None,
    asset_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve immutable provenance records for an observation or asset."""
    pid = await _resolve_project_id(db, current_user, project_id)
    service = IntelligenceQueryService(db)
    return await service.get_provenance_lineage(
        project_id=pid,
        observation_id=observation_id,
        asset_id=asset_id,
    )


@router.get("/provenance/verify/{provenance_id}")
async def verify_provenance_evidence(
    provenance_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cryptographically verify evidence file on disk against recorded SHA-256."""
    service = IntelligenceQueryService(db)
    result = await service.verify_provenance_evidence(provenance_id)
    if "error" in result and not result.get("verified"):
        if "not found" in result.get("error", "").lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=result["error"])
    return result


@router.get("/relationships/{asset_id}")
async def get_relationships(
    asset_id: str,
    direction: str = Query("both", pattern="^(incoming|outgoing|both)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve semantic relationships connecting to/from an asset."""
    service = IntelligenceQueryService(db)
    return await service.get_asset_relationships(asset_id, direction=direction)


@router.get("/traverse")
async def traverse_graph(
    start_canonical_id: str,
    project_id: str | None = None,
    max_depth: int = Query(2, ge=1, le=5),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Depth-bounded graph traversal from a root canonical identity."""
    pid = await _resolve_project_id(db, current_user, project_id)
    service = IntelligenceQueryService(db)
    result = await service.traverse_graph(
        project_id=pid,
        start_canonical_id=start_canonical_id,
        max_depth=max_depth,
    )
    if "error" in result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=result["error"])
    return result


class UnifiedIngestPayload(BaseModel):
    project_id: str | None = None
    source_tool_id: str
    raw_value: str
    asset_type: str | None = None
    observation_type: str = "observation.generic"
    observed_value: str | None = None
    attributes: dict[str, Any] = {}
    confidence: str = "CONFIRMED"
    confidence_score: float = 1.0
    source_tool_version: str | None = None
    source_adapter_id: str | None = None
    execution_id: str | None = None
    target_scope: str = "IN_SCOPE"
    parameters: dict[str, Any] | None = None
    raw_evidence_path: str | None = None
    raw_evidence_sha256: str | None = None
    evidence_ref: str | None = None
    related_to: list[dict[str, Any]] = []


@router.post("/ingest")
async def ingest_observation(
    payload: UnifiedIngestPayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Directly ingest an observation through the 12-step transactional pipeline."""
    pid = await _resolve_project_id(db, current_user, payload.project_id)
    pipeline = UnifiedIngestionPipeline(db)
    req = IngestionRequest(
        project_id=pid,
        source_tool_id=payload.source_tool_id,
        raw_value=payload.raw_value,
        asset_type=payload.asset_type,
        observation_type=payload.observation_type,
        observed_value=payload.observed_value,
        attributes=payload.attributes,
        confidence=payload.confidence,
        confidence_score=payload.confidence_score,
        source_tool_version=payload.source_tool_version,
        source_adapter_id=payload.source_adapter_id,
        execution_id=payload.execution_id,
        target_scope=payload.target_scope,
        parameters=payload.parameters,
        raw_evidence_path=payload.raw_evidence_path,
        raw_evidence_sha256=payload.raw_evidence_sha256,
        evidence_ref=payload.evidence_ref,
        related_to=payload.related_to,
    )
    result = await pipeline.ingest_single(req)
    if not result.success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.error)

    await db.commit()
    return {
        "success": True,
        "asset_id": result.asset.id if result.asset else None,
        "canonical_id": result.node.canonical_id if result.node else None,
        "observation_id": result.observation.id if result.observation else None,
        "provenance_id": result.provenance.id if result.provenance else None,
        "relationships_created": result.relationships_created,
        "status_transition": result.status_transition,
    }


@router.get("/diff/executions")
async def compare_executions(
    execution_id_1: str,
    execution_id_2: str,
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Differential analytics between two executions."""
    pid = await _resolve_project_id(db, current_user, project_id)
    engine = TemporalIntelligenceEngine(db)
    return await engine.compare_executions(pid, execution_id_1, execution_id_2)

