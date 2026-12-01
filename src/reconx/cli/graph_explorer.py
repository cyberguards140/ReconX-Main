"""
ReconX Stage 46 — Attack Surface Relationship Visualization & Graph Explorer CLI (`reconx graph`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.table import Table
import typer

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
from reconx.core.graph_explorer.security import redact_secrets_from_text, validate_safe_export_path

app = typer.Typer(help="Attack Surface Relationship Visualization & Interactive Graph Explorer (Stage 46)")
console = Console()


def _emit_json(payload: Any) -> None:
    print(redact_secrets_from_text(json.dumps(payload, indent=2, default=str)))


def _parse_set_overrides(pairs: List[str]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for item in pairs:
        if "=" not in item:
            raise typer.BadParameter(f"Invalid --set override '{item}'; expected KEY=VALUE.")
        k, v = item.split("=", 1)
        raw = v.strip()
        low = raw.lower()
        if low in ("true", "on", "yes", "1"):
            parsed: Any = True
        elif low in ("false", "off", "no", "0"):
            parsed = False
        else:
            try:
                parsed = int(raw)
            except ValueError:
                try:
                    parsed = float(raw)
                except ValueError:
                    parsed = raw
        out[k.strip()] = parsed
    return out


@app.command("profiles")
def cmd_profiles(json_out: bool = typer.Option(False, "--json-out")) -> None:
    """List Stage 46 graph profiles, mandatory guards & universal 60-parameter schema."""
    sch = get_stage46_parameter_schema()
    payload = {
        "profiles": {k: {"description": v["description"]} for k, v in GRAPH_EXPLORER_PROFILES.items()},
        "mandatory_guards": sorted(MANDATORY_GRAPH_GUARDS),
        "schema_summary": {
            "tool_id": sch.tool_id,
            "version": sch.version,
            "total_parameters": sch.total_parameters,
            "boolean_count": sch.boolean_count,
            "non_boolean_count": sch.non_boolean_count,
            "groups": sch.groups,
        },
    }
    if json_out:
        _emit_json(payload)
        return
    t = Table(title="Stage 46 Graph Explorer Profiles")
    t.add_column("Profile", style="cyan")
    t.add_column("Description")
    for k, v in GRAPH_EXPLORER_PROFILES.items():
        t.add_row(k, v["description"])
    console.print(t)


@app.command("overview")
def cmd_overview(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: Optional[str] = typer.Option(None, "--target"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Show persisted graph overview & relationship category metrics."""
    ov = graph_explorer_service.get_overview(workspace_id=workspace, target_scope=target)
    if json_out:
        _emit_json(ov)
        return
    t = Table(title=f"Stage 46 Graph Overview — workspace={workspace}")
    t.add_column("Metric", style="cyan")
    t.add_column("Value")
    for k, v in ov.items():
        t.add_row(str(k), str(v))
    console.print(t)


@app.command("stats")
def cmd_stats(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: Optional[str] = typer.Option(None, "--target"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Display relationship category & epistemic statistics for the workspace."""
    ov = graph_explorer_service.get_overview(workspace_id=workspace, target_scope=target)
    if json_out:
        _emit_json(ov)
        return
    console.print(
        f"Nodes={ov['graph_nodes']} Edges={ov['relationships']} "
        f"EvidenceBacked={ov['evidence_backed_relationships']} Inferred={ov['inferred_relationships']} "
        f"Conflicting={ov['conflicting_relationships']} Categories={ov['relationship_categories']}"
    )


@app.command("query")
def cmd_query(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: Optional[str] = typer.Option(None, "--target"),
    profile: str = typer.Option("overview_balanced", "--profile"),
    projection: Optional[str] = typer.Option(None, "--projection"),
    layout: Optional[str] = typer.Option(None, "--layout"),
    cluster_by: Optional[str] = typer.Option(None, "--cluster-by"),
    seed: Optional[str] = typer.Option(None, "--seed"),
    depth: Optional[int] = typer.Option(None, "--depth"),
    max_nodes: Optional[int] = typer.Option(None, "--max-nodes"),
    max_edges: Optional[int] = typer.Option(None, "--max-edges"),
    search: Optional[str] = typer.Option(None, "--search"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    set_opt: List[str] = typer.Option([], "--set", help="Explicit Stage 46 parameter override KEY=VALUE."),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Project and query a bounded attack-surface subgraph."""
    ov = _parse_set_overrides(set_opt)
    if target is not None:
        ov["target_scope"] = target
    if projection is not None:
        ov["projection"] = projection
    if layout is not None:
        ov["layout"] = layout
    if cluster_by is not None:
        ov["cluster_by"] = cluster_by
    if depth is not None:
        ov["max_depth"] = depth
    if max_nodes is not None:
        ov["max_nodes"] = max_nodes
    if max_edges is not None:
        ov["max_edges"] = max_edges
    if search is not None:
        ov["search_query"] = search
    if min_confidence is not None:
        ov["min_confidence"] = min_confidence

    flt = None
    if seed:
        flt = GraphFilterSpec(
            workspace_id=workspace,
            target_scope=target,
            projection=GraphProjectionType(ov.get("projection", "full")),
            layout=GraphLayoutType(ov.get("layout", "force_directed")),
            cluster_by=ClusterByMode(ov.get("cluster_by", "none")),
            seed_id=seed,
            max_depth=int(ov.get("max_depth", 2)),
            max_nodes=int(ov.get("max_nodes", 250)),
            max_edges=int(ov.get("max_edges", 600)),
            search_query=search,
            min_confidence=float(ov.get("min_confidence", 0.0)),
        )

    try:
        res = graph_explorer_service.query_graph(
            workspace_id=workspace,
            profile=profile,
            explicit_overrides=ov,
            filter_spec=flt,
            actor="cli-operator",
        )
    except (KeyError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(res)
        return
    console.print(
        f"Projection [cyan]{res['projection']}[/cyan] layout={res['layout']} "
        f"nodes={res['nodes_count']} edges={res['edges_count']} clusters={res['clusters_count']} truncated={res['truncated']}"
    )


@app.command("search")
def cmd_search(
    query: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: Optional[str] = typer.Option(None, "--target"),
    limit: int = typer.Option(50, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Search graph nodes across domains, IPs, URLs, APIs, technologies, certs & canonical IDs."""
    res = graph_explorer_service.search_nodes(query=query, workspace_id=workspace, target_scope=target, limit=limit)
    if json_out:
        _emit_json(res)
        return
    t = Table(title=f"Graph Search Results ({res['total']})")
    t.add_column("Graph ID", style="cyan")
    t.add_column("Type")
    t.add_column("Label")
    t.add_column("Rels")
    for n in res["items"]:
        t.add_row(n["graph_id"], n["entity_type"], n["display_label"], str(n["relationship_count"]))
    console.print(t)


@app.command("inspect-node")
def cmd_inspect_node(
    node_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: Optional[str] = typer.Option(None, "--target"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect a node's canonical identity, confidence, observations & connected relationships."""
    try:
        detail = graph_explorer_service.inspect_node(node_id, workspace_id=workspace, target_scope=target)
    except (KeyError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(detail)
        return
    nd = detail["node"]
    console.print(f"[cyan]{nd['graph_id']}[/cyan] ({nd['entity_type']}) {nd['display_label']} | edges={detail['incident_edges_count']}")


@app.command("inspect-edge")
def cmd_inspect_edge(
    relationship_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: Optional[str] = typer.Option(None, "--target"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect full supporting & contradictory evidence trail for a relationship edge."""
    try:
        detail = graph_explorer_service.inspect_edge(relationship_id, workspace_id=workspace, target_scope=target)
    except (KeyError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(detail)
        return
    ev = detail["evidence_trail"]
    console.print(
        f"[cyan]{ev['relationship_id']}[/cyan] {ev['source_entity']} -[{ev['relationship_type']}]-> {ev['target_entity']} "
        f"| state={ev['evidence_state']} conf={ev['confidence_score']} obs={len(ev['supporting_observations'])}"
    )


@app.command("neighbors")
def cmd_neighbors(
    seed_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    depth: int = typer.Option(2, "--depth"),
    direction: str = typer.Option("both", "--direction"),
    max_nodes: int = typer.Option(150, "--max-nodes"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Explore bounded neighbor subgraph around a seed canonical ID or label."""
    try:
        res = graph_explorer_service.query_graph(
            workspace_id=workspace,
            filter_spec=GraphFilterSpec(workspace_id=workspace, seed_id=seed_id, direction=direction, max_depth=depth, max_nodes=max_nodes),
            actor="cli-operator",
        )
    except (KeyError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(res)
        return
    console.print(f"Neighborhood of [cyan]{seed_id}[/cyan]: nodes={res['nodes_count']} edges={res['edges_count']} truncated={res['truncated']}")


@app.command("paths")
def cmd_paths(
    source_id: str = typer.Argument(...),
    target_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: Optional[str] = typer.Option(None, "--target"),
    max_depth: int = typer.Option(4, "--depth"),
    max_paths: int = typer.Option(10, "--max-paths"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Find bounded directed/undirected relationship paths connecting two graph nodes."""
    try:
        res = graph_explorer_service.find_paths(
            source_id=source_id, target_id=target_id, workspace_id=workspace, target_scope=target, max_depth=max_depth, max_paths=max_paths
        )
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(res)
        return
    console.print(f"Found [cyan]{res['paths_found']}[/cyan] bounded path(s) between {source_id} and {target_id}.")


@app.command("history")
def cmd_history(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    snapshot_id: Optional[str] = typer.Option(None, "--snapshot"),
    baseline: Optional[str] = typer.Option(None, "--baseline"),
    current: Optional[str] = typer.Option(None, "--current"),
    comparison_id: Optional[str] = typer.Option(None, "--comparison-id"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Retrieve historical snapshot graph or compare baseline vs current graph deltas (Stage 45)."""
    try:
        if comparison_id or (baseline and current):
            res = graph_explorer_service.compare_historical_graphs(
                workspace_id=workspace, comparison_id=comparison_id, baseline_snapshot_id=baseline, current_snapshot_id=current
            )
        elif snapshot_id:
            res = graph_explorer_service.get_historical_graph(snapshot_id=snapshot_id, workspace_id=workspace)
        else:
            res = {"snapshots": graph_explorer_service.list_historical_snapshots(workspace_id=workspace)}
    except (KeyError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(res)
        return
    console.print(res)


@app.command("views")
def cmd_views(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List saved personal graph views."""
    items = graph_explorer_service.list_views(workspace_id=workspace)
    if json_out:
        _emit_json([v.model_dump(mode="json") for v in items])
        return
    for v in items:
        console.print(f"{v.view_id} | {v.view_name} | proj={v.projection} layout={v.layout}")


@app.command("save-view")
def cmd_save_view(
    name: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: str = typer.Option("default", "--target"),
    projection: str = typer.Option("full", "--projection"),
    layout: str = typer.Option("force_directed", "--layout"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Save a personal graph view configuration without mutating underlying facts."""
    v = graph_explorer_service.save_view(SavedGraphView(
        workspace_id=workspace, target_scope=target, view_name=name, projection=projection, layout=layout
    ))
    if json_out:
        _emit_json(v.model_dump(mode="json"))
        return
    console.print(f"Saved view [cyan]{v.view_id}[/cyan] ({v.view_name}).")


@app.command("annotate")
def cmd_annotate(
    target_kind: str = typer.Option("node", "--kind"),
    target_ref: str = typer.Option(..., "--ref"),
    note: str = typer.Option(..., "--note"),
    tag: Optional[str] = typer.Option(None, "--tag"),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Add a personal annotation to a node, edge, cluster, view or comparison."""
    try:
        ann = graph_explorer_service.add_annotation(GraphAnnotation(
            workspace_id=workspace, target_kind=target_kind, target_ref_id=target_ref, note_text=note, tag=tag
        ))
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(ann.model_dump(mode="json"))
        return
    console.print(f"Added annotation [cyan]{ann.ann_id}[/cyan] on {ann.target_kind}:{ann.target_ref_id}.")


@app.command("validate")
def cmd_validate(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: Optional[str] = typer.Option(None, "--target"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Validate graph consistency (no orphan edges, provenance present, target scope boundaries intact)."""
    res = graph_explorer_service.validate_graph_consistency(workspace_id=workspace, target_scope=target)
    if json_out:
        _emit_json(res)
        return
    console.print(f"Graph consistency valid={res['valid']} nodes={res['nodes_checked']} edges={res['edges_checked']} orphans={res['orphan_edges_count']}")


@app.command("export")
def cmd_export(
    fmt: str = typer.Option("json", "--fmt"),
    projection: str = typer.Option("full", "--projection"),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: Optional[str] = typer.Option(None, "--target"),
    out: Optional[Path] = typer.Option(None, "--out"),
) -> None:
    """Export secret-redacted graph in JSON, CSV nodes/edges, GraphML XML, Markdown or HTML."""
    try:
        txt = graph_explorer_service.export_graph(
            workspace_id=workspace,
            target_scope=target,
            projection=GraphProjectionType(projection),
            fmt=fmt,
            actor="cli-operator",
        )
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if out:
        safe = validate_safe_export_path(str(out))
        safe.write_text(txt, encoding="utf-8")
        console.print(f"Exported sanitized {fmt} graph to {safe}")
        return
    print(txt)
