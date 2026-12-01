"""
ReconX Stage 46 — Attack Surface Relationship Visualization & Graph Explorer REST API.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.graph_explorer import (
    ClusterByMode,
    GRAPH_EXPLORER_PROFILES,
    GraphAnnotation,
    GraphFilterSpec,
    GraphLayoutType,
    GraphProjectionType,
    MANDATORY_GRAPH_GUARDS,
    SavedGraphView,
    get_stage46_parameter_schema,
    graph_explorer_service,
)
from reconx.core.graph_explorer.security import redact_secrets_from_text, validate_graph_id

router = APIRouter(tags=["graph-explorer"])


class GraphQueryPostRequest(BaseModel):
    workspace_id: str = Field(default="default")
    target_scope: Optional[str] = None
    profile: str = Field(default="overview_balanced")
    projection: Optional[str] = None
    layout: Optional[str] = None
    cluster_by: Optional[str] = None
    seed_id: Optional[str] = None
    direction: str = Field(default="both", pattern="^(both|in|out)$")
    max_depth: Optional[int] = Field(default=None, ge=1, le=5)
    max_nodes: Optional[int] = Field(default=None, ge=1, le=500)
    max_edges: Optional[int] = Field(default=None, ge=1, le=1500)
    search_query: Optional[str] = None
    snapshot_id: Optional[str] = None
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class SavedViewRequest(BaseModel):
    view_id: Optional[str] = None
    workspace_id: str = Field(default="default")
    target_scope: str = Field(default="default")
    view_name: str = Field(..., min_length=1, max_length=160)
    description: str = Field(default="", max_length=500)
    projection: str = Field(default="full")
    layout: str = Field(default="force_directed")
    filters: Dict[str, Any] = Field(default_factory=dict)
    viewport: Dict[str, Any] = Field(default_factory=dict)
    selected_nodes: List[str] = Field(default_factory=list)
    hidden_nodes: List[str] = Field(default_factory=list)
    pinned_nodes: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    snapshot_id: Optional[str] = None


class AnnotationCreateRequest(BaseModel):
    ann_id: Optional[str] = None
    workspace_id: str = Field(default="default")
    target_scope: str = Field(default="default")
    target_kind: str = Field(..., pattern="^(node|edge|cluster|view|comparison)$")
    target_ref_id: str = Field(..., min_length=1, max_length=256)
    note_text: str = Field(..., min_length=1, max_length=2000)
    tag: Optional[str] = Field(default=None, max_length=64)


class PreferencesRequest(BaseModel):
    workspace_id: str = Field(default="default")
    preference_key: str = Field(default="explorer_defaults", max_length=128)
    preferences: Dict[str, Any] = Field(default_factory=dict)


@router.get("/profiles")
def get_profiles(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    sch = get_stage46_parameter_schema()
    return {
        "profiles": GRAPH_EXPLORER_PROFILES,
        "schema": sch.model_dump(mode="json"),
        "mandatory_guards": sorted(MANDATORY_GRAPH_GUARDS),
    }


@router.get("/overview")
def get_overview(
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return graph_explorer_service.get_overview(workspace_id=workspace_id, target_scope=target_scope)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/graph")
def get_projected_graph(
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    profile: str = Query("overview_balanced"),
    projection: Optional[str] = Query(None),
    layout: Optional[str] = Query(None),
    cluster_by: Optional[str] = Query(None),
    seed_id: Optional[str] = Query(None),
    direction: str = Query("both", pattern="^(both|in|out)$"),
    max_depth: Optional[int] = Query(None, ge=1, le=5),
    max_nodes: Optional[int] = Query(None, ge=1, le=500),
    max_edges: Optional[int] = Query(None, ge=1, le=1500),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    search_query: Optional[str] = Query(None),
    node_types: Optional[str] = Query(None),
    relationship_types: Optional[str] = Query(None),
    source_filter: Optional[str] = Query(None),
    snapshot_id: Optional[str] = Query(None),
    include_inferred: Optional[bool] = Query(None),
    include_unverified: Optional[bool] = Query(None),
    include_tool_ecosystem: Optional[bool] = Query(None),
    enable_clustering: Optional[bool] = Query(None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    ov: Dict[str, Any] = {}
    for k, v in (
        ("target_scope", target_scope),
        ("projection", projection),
        ("layout", layout),
        ("cluster_by", cluster_by),
        ("max_depth", max_depth),
        ("max_nodes", max_nodes),
        ("max_edges", max_edges),
        ("min_confidence", min_confidence),
        ("search_query", search_query),
        ("node_types", node_types),
        ("relationship_types", relationship_types),
        ("source_filter", source_filter),
        ("snapshot_id", snapshot_id),
        ("include_inferred", include_inferred),
        ("include_unverified", include_unverified),
        ("include_tool_ecosystem", include_tool_ecosystem),
        ("enable_clustering", enable_clustering),
    ):
        if v is not None:
            ov[k] = v
    flt = None
    if seed_id or direction != "both":
        flt = GraphFilterSpec(
            workspace_id=workspace_id,
            target_scope=target_scope,
            projection=GraphProjectionType(projection or GRAPH_EXPLORER_PROFILES.get(profile, {}).get("projection", "full")),
            layout=GraphLayoutType(layout or GRAPH_EXPLORER_PROFILES.get(profile, {}).get("layout", "force_directed")),
            cluster_by=ClusterByMode(cluster_by or GRAPH_EXPLORER_PROFILES.get(profile, {}).get("cluster_by", "none")),
            seed_id=seed_id,
            direction=direction,
            max_depth=max_depth or 2,
            max_nodes=max_nodes or 250,
            max_edges=max_edges or 600,
            min_confidence=min_confidence or 0.0,
            search_query=search_query,
            snapshot_id=snapshot_id,
            include_inferred=True if include_inferred is None else include_inferred,
            include_unverified=True if include_unverified is None else include_unverified,
            include_tool_ecosystem=bool(include_tool_ecosystem),
        )
    try:
        return graph_explorer_service.query_graph(
            workspace_id=workspace_id,
            profile=profile,
            explicit_overrides=ov,
            filter_spec=flt,
            actor=getattr(current_user, "username", "viewer"),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/query")
def post_projected_graph(
    req: GraphQueryPostRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    ov = dict(req.explicit_options)
    if req.target_scope is not None:
        ov["target_scope"] = req.target_scope
    if req.projection is not None:
        ov["projection"] = req.projection
    if req.layout is not None:
        ov["layout"] = req.layout
    if req.cluster_by is not None:
        ov["cluster_by"] = req.cluster_by
    if req.max_depth is not None:
        ov["max_depth"] = req.max_depth
    if req.max_nodes is not None:
        ov["max_nodes"] = req.max_nodes
    if req.max_edges is not None:
        ov["max_edges"] = req.max_edges
    if req.search_query is not None:
        ov["search_query"] = req.search_query
    if req.snapshot_id is not None:
        ov["snapshot_id"] = req.snapshot_id

    flt = None
    if req.seed_id:
        flt = GraphFilterSpec(
            workspace_id=req.workspace_id,
            target_scope=req.target_scope,
            seed_id=req.seed_id,
            direction=req.direction,
            max_depth=req.max_depth or 2,
            max_nodes=req.max_nodes or 250,
            max_edges=req.max_edges or 600,
            snapshot_id=req.snapshot_id,
        )
    try:
        return graph_explorer_service.query_graph(
            workspace_id=req.workspace_id,
            profile=req.profile,
            explicit_overrides=ov,
            filter_spec=flt,
            actor=getattr(current_user, "username", "viewer"),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/nodes/search")
def search_nodes(
    query: str = Query("", max_length=256),
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return graph_explorer_service.search_nodes(query=query, workspace_id=workspace_id, target_scope=target_scope, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/nodes/{node_id:path}")
def get_node_detail(
    node_id: str,
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return graph_explorer_service.inspect_node(node_id, workspace_id=workspace_id, target_scope=target_scope)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/edges/{relationship_id}")
def get_edge_detail(
    relationship_id: str,
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return graph_explorer_service.inspect_edge(relationship_id, workspace_id=workspace_id, target_scope=target_scope)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/neighbors/{seed_id:path}")
def expand_neighbors(
    seed_id: str,
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    direction: str = Query("both", pattern="^(both|in|out)$"),
    depth: int = Query(2, ge=1, le=5),
    max_nodes: int = Query(150, ge=1, le=500),
    max_edges: int = Query(400, ge=1, le=1500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        validate_graph_id(seed_id, "seed_id")
        return graph_explorer_service.query_graph(
            workspace_id=workspace_id,
            filter_spec=GraphFilterSpec(
                workspace_id=workspace_id,
                target_scope=target_scope,
                seed_id=seed_id,
                direction=direction,
                max_depth=depth,
                max_nodes=max_nodes,
                max_edges=max_edges,
            ),
            actor=getattr(current_user, "username", "viewer"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/paths")
def explore_paths(
    source_id: str = Query(..., min_length=1, max_length=256),
    target_id: str = Query(..., min_length=1, max_length=256),
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    projection: str = Query("full"),
    max_depth: int = Query(4, ge=1, le=5),
    max_paths: int = Query(10, ge=1, le=25),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        proj_e = GraphProjectionType(projection)
        return graph_explorer_service.find_paths(
            source_id=source_id,
            target_id=target_id,
            workspace_id=workspace_id,
            target_scope=target_scope,
            projection=proj_e,
            max_depth=max_depth,
            max_paths=max_paths,
            actor=getattr(current_user, "username", "viewer"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/validate")
def validate_consistency(
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return graph_explorer_service.validate_graph_consistency(workspace_id=workspace_id, target_scope=target_scope)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/history/snapshots")
def list_history_snapshots(
    workspace_id: str = Query("default"),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    snaps = graph_explorer_service.list_historical_snapshots(workspace_id=workspace_id, limit=limit)
    return {"total": len(snaps), "items": snaps}


@router.get("/history/graph")
def get_history_graph(
    snapshot_id: str = Query(...),
    workspace_id: str = Query("default"),
    layout: str = Query("hierarchical"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return graph_explorer_service.get_historical_graph(
            snapshot_id=snapshot_id, workspace_id=workspace_id, layout=GraphLayoutType(layout)
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/history/compare")
def compare_history_graphs(
    workspace_id: str = Query("default"),
    comparison_id: Optional[str] = Query(None),
    baseline_snapshot_id: Optional[str] = Query(None),
    current_snapshot_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return graph_explorer_service.compare_historical_graphs(
            workspace_id=workspace_id,
            comparison_id=comparison_id,
            baseline_snapshot_id=baseline_snapshot_id,
            current_snapshot_id=current_snapshot_id,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/views")
def list_saved_views(
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    views = graph_explorer_service.list_views(workspace_id=workspace_id, target_scope=target_scope)
    return {"total": len(views), "items": [v.model_dump(mode="json") for v in views]}


@router.post("/views")
def save_graph_view(
    req: SavedViewRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        kwargs: Dict[str, Any] = {
            "workspace_id": req.workspace_id,
            "target_scope": req.target_scope,
            "view_name": req.view_name,
            "description": req.description,
            "projection": GraphProjectionType(req.projection).value,
            "layout": GraphLayoutType(req.layout).value,
            "filters": req.filters,
            "viewport": req.viewport,
            "selected_nodes": req.selected_nodes,
            "hidden_nodes": req.hidden_nodes,
            "pinned_nodes": req.pinned_nodes,
            "snapshot_id": req.snapshot_id,
            "created_by": getattr(current_user, "username", "operator"),
        }
        if req.view_id:
            kwargs["view_id"] = validate_graph_id(req.view_id, "view_id")
        v = graph_explorer_service.save_view(SavedGraphView(**kwargs))
        return {"view": v.model_dump(mode="json")}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/views/{view_id}")
def delete_saved_view(
    view_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        ok = graph_explorer_service.delete_view(view_id, workspace_id=workspace_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not ok:
        raise HTTPException(status_code=404, detail="Saved view not found")
    return {"deleted": True, "view_id": view_id}


@router.get("/annotations")
def list_annotations(
    workspace_id: str = Query("default"),
    target_kind: Optional[str] = Query(None),
    target_ref_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    anns = graph_explorer_service.list_annotations(workspace_id=workspace_id, target_kind=target_kind, target_ref_id=target_ref_id)
    return {"total": len(anns), "items": [a.model_dump(mode="json") for a in anns]}


@router.post("/annotations")
def create_annotation(
    req: AnnotationCreateRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        kwargs: Dict[str, Any] = {
            "workspace_id": req.workspace_id,
            "target_scope": req.target_scope,
            "target_kind": req.target_kind,
            "target_ref_id": req.target_ref_id,
            "note_text": req.note_text,
            "tag": req.tag,
            "author": getattr(current_user, "username", "operator"),
        }
        if req.ann_id:
            kwargs["ann_id"] = validate_graph_id(req.ann_id, "ann_id")
        ann = graph_explorer_service.add_annotation(GraphAnnotation(**kwargs))
        return {"annotation": ann.model_dump(mode="json")}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/annotations/{ann_id}")
def delete_annotation(
    ann_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        ok = graph_explorer_service.delete_annotation(ann_id, workspace_id=workspace_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not ok:
        raise HTTPException(status_code=404, detail="Annotation not found")
    return {"deleted": True, "ann_id": ann_id}


@router.post("/preferences")
def save_preferences(
    req: PreferencesRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        graph_explorer_service.repository.save_preferences(
            req.workspace_id,
            req.preference_key,
            req.preferences,
            actor=getattr(current_user, "username", "operator"),
        )
        return {"saved": True, "preference_key": req.preference_key}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/audits")
def list_audits(
    workspace_id: str = Query("default"),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    items = graph_explorer_service.repository.list_audits(workspace_id=workspace_id, limit=limit)
    return {"total": len(items), "items": items}


@router.get("/export")
def export_graph(
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    projection: str = Query("full"),
    fmt: str = Query("json", pattern="^(json|csv_nodes|csv_edges|csv|graphml|markdown|md|html)$"),
    max_records: int = Query(2500, ge=1, le=5000),
    current_user: User = Depends(get_current_user),
) -> Response:
    try:
        txt = redact_secrets_from_text(
            graph_explorer_service.export_graph(
                workspace_id=workspace_id,
                target_scope=target_scope,
                projection=GraphProjectionType(projection),
                fmt=fmt,
                max_records=max_records,
                actor=getattr(current_user, "username", "viewer"),
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    media = {
        "json": "application/json",
        "csv_nodes": "text/csv",
        "csv_edges": "text/csv",
        "csv": "text/csv",
        "graphml": "application/graphml+xml",
        "markdown": "text/markdown",
        "md": "text/markdown",
        "html": "text/html",
    }.get(fmt.lower(), "text/plain")
    return Response(content=txt, media_type=media)
