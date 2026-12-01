"""
ReconX Stage 47 — Cross-Source Repository Correlation Engine.

Connects discovered repositories, references, package manifests, dependencies, and build
artifacts cleanly with Stage 7/30-38/43-44 entities without mutating prior tables.
"""

from __future__ import annotations

from typing import Dict, List
from urllib.parse import urlparse

from sqlalchemy import text
from sqlalchemy.engine import Engine

from reconx.core.repo_intel.models import (
    BuildArtifactRecord,
    EvidenceKind,
    PackageManifestRecord,
    RepoCorrelationRecord,
    RepositoryRecord,
    RepositoryReference,
)
from reconx.core.repo_intel.security import sanitize_workspace_id


class RepoCorrelationEngine:
    """Builds transparent, explainable relationships between repos and ReconX assets."""

    @staticmethod
    def build_correlations(
        *,
        workspace_id: str,
        target_scope: str,
        repos: List[RepositoryRecord],
        refs: List[RepositoryReference],
        manifests: List[PackageManifestRecord],
        artifacts: List[BuildArtifactRecord],
        engine: Engine | None = None,
    ) -> List[RepoCorrelationRecord]:
        ws = sanitize_workspace_id(workspace_id)
        corrs: List[RepoCorrelationRecord] = []
        seen: set[tuple[str, str, str]] = set()

        def _add(
            repo_id: str,
            entity_cid: str,
            etype: str,
            eval_str: str,
            rtype: str,
            ev: EvidenceKind,
            conf: float,
            expl: str,
        ) -> None:
            k = (repo_id, entity_cid, rtype)
            if k in seen:
                return
            seen.add(k)
            corrs.append(
                RepoCorrelationRecord(
                    workspace_id=ws,
                    target_scope=target_scope,
                    repo_id=repo_id,
                    entity_canonical_id=entity_cid,
                    entity_type=etype,
                    entity_value=eval_str,
                    relationship_type=rtype,
                    evidence_kind=ev,
                    confidence_score=conf,
                    source_count=1,
                    explanation=expl,
                )
            )

        repos_by_id: Dict[str, RepositoryRecord] = {r.repo_id: r for r in repos}

        # 1. Repository <-> Source Web Host / JS Asset / URL references
        for ref in refs:
            repo = repos_by_id.get(ref.repo_id)
            if not repo:
                continue
            parsed = urlparse(ref.source_url)
            host = (parsed.hostname or "").lower()
            if host:
                _add(
                    repo.repo_id,
                    f"host:{host}",
                    "hostname",
                    host,
                    "repository_referenced_by_host",
                    EvidenceKind.DIRECTLY_OBSERVED,
                    min(0.95, ref.confidence_score),
                    f"Repository {repo.canonical_url} was directly observed on host {host} via {ref.discovery_method}.",
                )
            _add(
                repo.repo_id,
                f"asset:{ref.source_url[:180]}",
                "web_asset",
                ref.source_url[:512],
                "repository_referenced_by_asset",
                EvidenceKind.DIRECTLY_OBSERVED,
                min(0.95, ref.confidence_score),
                f"Observed reference '{ref.reference_type.value}' in {ref.source_url}.",
            )

        # 2. Manifest & Package ecosystem linkages
        for man in manifests:
            target_repo_id = man.repo_id or (repos[0].repo_id if len(repos) == 1 else None)
            if target_repo_id:
                _add(
                    target_repo_id,
                    f"manifest:{man.ecosystem.value}:{man.manifest_format}",
                    "package_manifest",
                    f"{man.manifest_format} ({man.source_url})",
                    "manifest_linked_to_repository",
                    EvidenceKind.DERIVED,
                    0.84,
                    f"Manifest {man.manifest_format} ({man.ecosystem.value}) with {len(man.dependencies)} dependencies.",
                )
                for dep in man.dependencies[:50]:
                    _add(
                        target_repo_id,
                        f"pkg:{dep.ecosystem.value}:{dep.package_name.lower()}",
                        "package",
                        f"{dep.ecosystem.value}:{dep.package_name}",
                        "uses_package_dependency",
                        EvidenceKind.SOURCE_REPORTED,
                        0.82 if dep.dependency_state.value == "locked" else 0.72,
                        f"Dependency {dep.package_name} ({dep.dependency_state.value}) in {man.manifest_format}.",
                    )

        # 3. Build artifacts attached cleanly by matching source host/origin
        host_to_repo_ids: Dict[str, List[str]] = {}
        for ref in refs:
            h = (urlparse(ref.source_url).hostname or "").lower()
            if h:
                host_to_repo_ids.setdefault(h, []).append(ref.repo_id)

        for art in artifacts:
            h = (urlparse(art.source_url).hostname or "").lower()
            matched_rids = host_to_repo_ids.get(h, [])
            if not matched_rids and len(repos) == 1:
                matched_rids = [repos[0].repo_id]
            for rid in matched_rids[:3]:
                _add(
                    rid,
                    f"artifact:{art.artifact_category.value}:{art.art_id}",
                    "build_artifact",
                    f"{art.build_tool} ({art.source_url})",
                    "host_exposes_build_artifact",
                    EvidenceKind.INFERRED if not h else EvidenceKind.DERIVED,
                    art.confidence_score,
                    f"Build artifact {art.artifact_category.value} via {art.build_tool} co-located on {h or art.source_url}.",
                )

        # 4. Cross-stage Stage 43 canonical entity match (optional DB lookup when tables exist)
        if engine is not None and repos:
            try:
                with engine.connect() as conn:
                    has_corr = conn.execute(
                        text("SELECT name FROM sqlite_master WHERE type='table' AND name='dedup_records'")
                    ).fetchone()
                    if has_corr:
                        for repo in repos:
                            rows = conn.execute(
                                text(
                                    "SELECT canonical_id, record_type, normalized_key FROM dedup_records "
                                    "WHERE LOWER(normalized_key) LIKE :pat LIMIT 5"
                                ),
                                {"pat": f"%{repo.repo_name.lower()}%"} if repo.repo_name else {"pat": ""},
                            ).fetchall()
                            for cid, rtype, nkey in rows:
                                _add(
                                    repo.repo_id,
                                    str(cid),
                                    str(rtype or "canonical_entity"),
                                    str(nkey),
                                    "linked_stage43_entity",
                                    EvidenceKind.INFERRED,
                                    0.65,
                                    f"Matched Stage 43 deduplicated record {nkey} by repository name.",
                                )
            except Exception:
                pass

        return corrs
