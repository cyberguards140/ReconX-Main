"""
ReconX Stage 44 — Relationship Graph Integration (Stage 22 + Stage 7 Bridges),
Bounded Neighborhood Traversal, and Application / Infrastructure / Cross-App Views.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.correlation.models import (
    EpistemicClass,
    GraphQueryParams,
    RelationshipDirection,
    RelationshipRecord,
    RelationshipState,
)
from reconx.core.correlation.security import clamp_graph_bounds
from reconx.core.correlation.taxonomy import get_taxonomy_spec


class CorrelationGraphEngine:
    """Extends Stage 22/7 graph infrastructure with bounded traversal and multi-perspective views."""

    @staticmethod
    def filter_edges(relationships: List[RelationshipRecord], q: GraphQueryParams) -> List[RelationshipRecord]:
        allowed_rels = {r.strip().lower() for r in q.relationship_types if r.strip()} if q.relationship_types else None
        allowed_eps = {e.strip().lower() for e in q.epistemic_classes if e.strip()} if q.epistemic_classes else None
        src_filter = q.source_tool.strip().lower() if q.source_tool else None
        cutoff: Optional[datetime] = None
        if q.time_window_days:
            cutoff = datetime.now(timezone.utc) - timedelta(days=q.time_window_days)

        out: List[RelationshipRecord] = []
        for r in relationships:
            if not q.include_tool_ecosystem and r.is_tool_ecosystem:
                continue
            if r.confidence_score < q.min_confidence:
                continue
            if q.target_scope and r.target_scope != q.target_scope and r.target_scope != "default":
                continue
            if allowed_rels and r.relationship_type.value not in allowed_rels:
                continue
            if allowed_eps and r.epistemic_class.value not in allowed_eps:
                continue
            if src_filter and not any(src_filter in s.lower() for s in r.source_tools):
                continue
            if cutoff:
                lobs = r.last_observed_at if r.last_observed_at.tzinfo else r.last_observed_at.replace(tzinfo=timezone.utc)
                if lobs < cutoff:
                    continue
            out.append(r)
        return out

    @staticmethod
    def traverse_bounded(relationships: List[RelationshipRecord], query: GraphQueryParams) -> Dict[str, Any]:
        """Bounded BFS graph expansion preventing unbounded scans and giant graphs."""
        max_depth, max_nodes, max_edges = clamp_graph_bounds(query.max_depth, query.max_nodes, query.max_edges)
        filtered = CorrelationGraphEngine.filter_edges(relationships, query)

        adj: Dict[str, List[Tuple[RelationshipRecord, str]]] = {}
        nodes_meta: Dict[str, Dict[str, Any]] = {}

        def _ensure_node(cid: str, etype: str, val: str, scope: str) -> None:
            if cid not in nodes_meta:
                nodes_meta[cid] = {
                    "id": cid,
                    "canonical_id": cid,
                    "entity_type": etype,
                    "label": val,
                    "target_scope": scope,
                }

        for r in filtered:
            _ensure_node(r.source_canonical_id, r.source_entity_type, r.source_value, r.target_scope)
            _ensure_node(r.target_canonical_id, r.target_entity_type, r.target_value, r.target_scope)
            adj.setdefault(r.source_canonical_id, []).append((r, r.target_canonical_id))
            adj.setdefault(r.target_canonical_id, []).append((r, r.source_canonical_id))

        seed_id: Optional[str] = None
        if query.seed_canonical_id:
            s_clean = query.seed_canonical_id.strip().lower()
            if s_clean in nodes_meta:
                seed_id = s_clean
            else:
                for nid, meta in nodes_meta.items():
                    if nid.lower() == s_clean or meta["label"].lower() == s_clean:
                        seed_id = nid
                        break

        if query.seed_canonical_id and not seed_id:
            return {
                "workspace_id": query.workspace_id,
                "seed": query.seed_canonical_id,
                "depth_limit": max_depth,
                "nodes": [],
                "edges": [],
                "truncated": False,
            }

        visited_nodes: List[Dict[str, Any]] = []
        visited_node_ids: Set[str] = set()
        selected_edges: Dict[str, RelationshipRecord] = {}
        truncated = False

        if seed_id:
            visited_node_ids.add(seed_id)
            visited_nodes.append(nodes_meta[seed_id])
            queue: deque[Tuple[str, int]] = deque([(seed_id, 0)])
            while queue:
                curr, depth = queue.popleft()
                if depth >= max_depth:
                    continue
                for r, nbr in adj.get(curr, []):
                    if len(selected_edges) >= max_edges or len(visited_node_ids) >= max_nodes:
                        truncated = True
                        break
                    selected_edges[r.relationship_id] = r
                    if nbr not in visited_node_ids:
                        if len(visited_node_ids) >= max_nodes:
                            truncated = True
                            continue
                        visited_node_ids.add(nbr)
                        visited_nodes.append(nodes_meta[nbr])
                        queue.append((nbr, depth + 1))
        else:
            # No specific seed: select highest-confidence relationships within strict node/edge budget
            ranked = sorted(filtered, key=lambda x: (-x.confidence_score, x.relationship_id))
            for r in ranked:
                if len(selected_edges) >= max_edges or len(visited_node_ids) >= max_nodes:
                    truncated = True
                    break
                selected_edges[r.relationship_id] = r
                for cid in (r.source_canonical_id, r.target_canonical_id):
                    if cid not in visited_node_ids and len(visited_node_ids) < max_nodes:
                        visited_node_ids.add(cid)
                        visited_nodes.append(nodes_meta[cid])

        return {
            "workspace_id": query.workspace_id,
            "seed": seed_id or query.seed_canonical_id,
            "depth_limit": max_depth,
            "node_limit": max_nodes,
            "edge_limit": max_edges,
            "nodes_count": len(visited_nodes),
            "edges_count": len(selected_edges),
            "truncated": truncated,
            "nodes": visited_nodes,
            "edges": [
                {
                    "id": e.relationship_id,
                    "source": e.source_canonical_id,
                    "target": e.target_canonical_id,
                    "relationship_type": e.relationship_type.value,
                    "direction": e.direction.value,
                    "epistemic_class": e.epistemic_class.value,
                    "confidence_score": e.confidence_score,
                    "confidence_label": e.confidence_label.value,
                    "independent_source_count": e.independent_source_count,
                    "observation_count": e.observation_count,
                    "has_conflicts": e.has_conflicts,
                    "ownership_implied": e.ownership_implied,
                    "rule_id": e.rule_id,
                    "source_tools": e.source_tools,
                    "explanation": e.explanation,
                    "first_observed_at": e.first_observed_at.isoformat(),
                    "last_observed_at": e.last_observed_at.isoformat(),
                }
                for e in selected_edges.values()
            ],
        }

    @staticmethod
    def project_to_stage22_topology(target: str, relationships: List[RelationshipRecord]) -> Dict[str, Any]:
        """Project Stage 44 relationships cleanly onto Stage 22 TopologyNode/TopologyEdge primitives."""
        from reconx.core.topology.models import (
            EvidenceProvenanceType,
            RelationshipDirection as TDir,
            TopologyEdge,
            TopologyNode,
            TopologyRelationshipType,
        )

        nodes_map: Dict[str, TopologyNode] = {}
        edges_list: List[TopologyEdge] = []
        ep_to_s22 = {
            EpistemicClass.DIRECTLY_OBSERVED: EvidenceProvenanceType.DIRECTLY_OBSERVED,
            EpistemicClass.DERIVED: EvidenceProvenanceType.PROTOCOL_DERIVED,
            EpistemicClass.SOURCE_REPORTED: EvidenceProvenanceType.SOURCE_REPORTED,
            EpistemicClass.INFERRED: EvidenceProvenanceType.INFERRED,
        }
        valid_t22 = {t.value for t in TopologyRelationshipType}

        for r in relationships:
            if r.is_tool_ecosystem:
                continue
            spec = get_taxonomy_spec(r.relationship_type)
            t22_rel_str = spec.stage22_mapping if spec and spec.stage22_mapping in valid_t22 else TopologyRelationshipType.SHARED_INFRASTRUCTURE.value
            for cid, etype, val in (
                (r.source_canonical_id, r.source_entity_type, r.source_value),
                (r.target_canonical_id, r.target_entity_type, r.target_value),
            ):
                if cid not in nodes_map:
                    nodes_map[cid] = TopologyNode(
                        id=cid,
                        canonical_id=cid,
                        entity_type=etype.upper(),
                        label=val,
                        confidence_score=r.confidence_score,
                    )
            edges_list.append(
                TopologyEdge(
                    id=r.relationship_id[:32],
                    source_id=r.source_canonical_id,
                    target_id=r.target_canonical_id,
                    relationship_type=TopologyRelationshipType(t22_rel_str),
                    directionality=TDir.UNDIRECTED if r.direction == RelationshipDirection.UNDIRECTED else TDir.DIRECTED,
                    evidence_type=ep_to_s22.get(r.epistemic_class, EvidenceProvenanceType.CORRELATED),
                    confidence=r.confidence_score,
                    confidence_level=r.confidence_label.value.upper(),
                    source_tool=",".join(r.source_tools[:3]) or "stage44_correlation",
                    metadata={
                        "stage44_rel_type": r.relationship_type.value,
                        "epistemic_class": r.epistemic_class.value,
                        "ownership_implied": r.ownership_implied,
                        "independent_sources": r.independent_source_count,
                    },
                )
            )
        return {"target": target, "nodes": list(nodes_map.values()), "edges": edges_list}

    @staticmethod
    async def sync_to_stage7_attack_surface(session: AsyncSession, project_id: str, relationships: List[RelationshipRecord]) -> int:
        from reconx.core.intelligence.graph import AttackSurfaceGraph

        asg = AttackSurfaceGraph(session)
        synced = 0
        for r in relationships:
            if r.is_tool_ecosystem:
                continue
            s_node = await asg.upsert_node(project_id, r.source_canonical_id, r.source_entity_type, r.source_value, confidence_score=r.confidence_score)
            t_node = await asg.upsert_node(project_id, r.target_canonical_id, r.target_entity_type, r.target_value, confidence_score=r.confidence_score)
            await asg.upsert_edge(
                project_id,
                s_node.id,
                t_node.id,
                r.relationship_type.value.upper(),
                confidence=r.confidence_score,
                source_system="STAGE44_CORRELATOR",
                metadata={"epistemic_class": r.epistemic_class.value, "ownership_implied": r.ownership_implied},
            )
            synced += 1
        return synced

    @staticmethod
    def build_application_view(workspace_id: str, app_query: str, relationships: List[RelationshipRecord]) -> Dict[str, Any]:
        q_l = app_query.strip().lower()
        seeds = {
            r.source_canonical_id
            for r in relationships
            if not q_l or q_l in r.source_value.lower() or q_l in r.target_value.lower() or q_l == r.source_canonical_id.lower()
        } | {
            r.target_canonical_id
            for r in relationships
            if not q_l or q_l in r.source_value.lower() or q_l in r.target_value.lower()
        }

        sections: Dict[str, List[Dict[str, Any]]] = {
            "domains_and_hostnames": [],
            "origins_and_pages": [],
            "frontend_js_assets": [],
            "api_endpoints_and_schemas": [],
            "backend_communications": [],
            "technologies_and_lifecycle": [],
            "certificates_and_infrastructure": [],
            "external_dependencies": [],
        }
        epistemic_counts: Dict[str, int] = {}

        for r in relationships:
            if r.is_tool_ecosystem:
                continue
            if seeds and r.source_canonical_id not in seeds and r.target_canonical_id not in seeds:
                continue
            epistemic_counts[r.epistemic_class.value] = epistemic_counts.get(r.epistemic_class.value, 0) + 1
            entry = {
                "relationship_id": r.relationship_id,
                "source": r.source_value,
                "source_type": r.source_entity_type,
                "relationship_type": r.relationship_type.value,
                "target": r.target_value,
                "target_type": r.target_entity_type,
                "epistemic_class": r.epistemic_class.value,
                "confidence": r.confidence_score,
                "sources": r.source_tools,
            }
            fam = (get_taxonomy_spec(r.relationship_type).family if get_taxonomy_spec(r.relationship_type) else "web")
            if fam == "domain_dns":
                sections["domains_and_hostnames"].append(entry)
            elif fam == "web" and "cdn" not in r.relationship_type.value and "waf" not in r.relationship_type.value and "hosting" not in r.relationship_type.value:
                sections["origins_and_pages"].append(entry)
            elif "asset" in r.relationship_type.value or "js" in r.relationship_type.value or "call_site" in r.relationship_type.value:
                sections["frontend_js_assets"].append(entry)
            elif fam == "js_api" and "backend" not in r.relationship_type.value:
                sections["api_endpoints_and_schemas"].append(entry)
            elif "backend" in r.relationship_type.value or "api_group_associated" in r.relationship_type.value:
                sections["backend_communications"].append(entry)
            elif fam == "technology":
                sections["technologies_and_lifecycle"].append(entry)
            elif fam in ("network", "infrastructure") or "cdn" in r.relationship_type.value or "waf" in r.relationship_type.value or "hosting" in r.relationship_type.value:
                sections["certificates_and_infrastructure"].append(entry)
            else:
                sections["external_dependencies"].append(entry)

        return {
            "workspace_id": workspace_id,
            "application_filter": app_query,
            "epistemic_breakdown": epistemic_counts,
            "sections": sections,
        }

    @staticmethod
    def build_infrastructure_view(workspace_id: str, subject_query: str, relationships: List[RelationshipRecord]) -> Dict[str, Any]:
        q_l = subject_query.strip().lower()
        sections: Dict[str, List[Dict[str, Any]]] = {
            "dns_chains": [],
            "ip_and_asn": [],
            "services_and_tls": [],
            "cdn_waf_reverse_proxy": [],
            "hosting_providers": [],
            "shared_infrastructure": [],
        }
        for r in relationships:
            if r.is_tool_ecosystem:
                continue
            if q_l and q_l not in r.source_value.lower() and q_l not in r.target_value.lower() and q_l != r.source_canonical_id.lower():
                continue
            rt = r.relationship_type.value
            entry = {
                "relationship_id": r.relationship_id,
                "source": r.source_value,
                "relationship_type": rt,
                "target": r.target_value,
                "epistemic_class": r.epistemic_class.value,
                "confidence": r.confidence_score,
                "ownership_implied": r.ownership_implied,
                "explanation": r.explanation,
            }
            if "shares_" in rt:
                sections["shared_infrastructure"].append(entry)
            elif rt in ("domain_uses_cdn", "web_origin_uses_cdn", "web_origin_protected_by_waf", "domain_uses_reverse_proxy", "origin_observation_associated_with_edge"):
                sections["cdn_waf_reverse_proxy"].append(entry)
            elif "hosting" in rt or "deployed_on_platform" in rt:
                sections["hosting_providers"].append(entry)
            elif rt.startswith("ip_") or rt.startswith("service_") or rt.startswith("port_"):
                if "asn" in rt or "cidr" in rt:
                    sections["ip_and_asn"].append(entry)
                else:
                    sections["services_and_tls"].append(entry)
            elif "dns" in rt or "resolves_to" in rt or "cname" in rt or "nameserver" in rt or "mail" in rt:
                sections["dns_chains"].append(entry)

        return {
            "workspace_id": workspace_id,
            "subject_filter": subject_query,
            "ownership_notice": "Shared IPs, nameservers, CDNs, or hosting providers do NOT establish common administrative ownership.",
            "sections": sections,
        }

    @staticmethod
    def build_cross_application_view(workspace_id: str, relationships: List[RelationshipRecord]) -> Dict[str, Any]:
        """Identify shared assets, APIs, technologies, certs and hosting across multiple subjects without inferring ownership."""
        target_to_sources: Dict[Tuple[str, str], Dict[str, RelationshipRecord]] = {}
        for r in relationships:
            if r.is_tool_ecosystem:
                continue
            key = (r.target_entity_type, r.target_value)
            target_to_sources.setdefault(key, {})[r.source_value] = r

        shared_items: List[Dict[str, Any]] = []
        for (ttype, tval), src_map in sorted(target_to_sources.items()):
            if len(src_map) < 2:
                continue
            shared_items.append({
                "shared_entity_type": ttype,
                "shared_entity_value": tval,
                "consumer_count": len(src_map),
                "consumers": sorted(src_map.keys())[:25],
                "relationship_types": sorted({r.relationship_type.value for r in src_map.values()}),
                "ownership_implied": False,
                "note": "Shared resource/infrastructure footprint only — separate from organizational ownership.",
            })
        return {
            "workspace_id": workspace_id,
            "shared_footprint_count": len(shared_items),
            "ownership_notice": "Shared infrastructure, technology or public assets never prove common ownership.",
            "shared_items": shared_items[:200],
        }
