"""
ReconX Stage 49 — Unified Cross-Stage Evidence Management, Indexing & Cryptographic Integrity.

Connects Stage 6 EvidenceManager (manifests/raw_outputs), Stage 7 AttackSurfaceEvidenceLink /
EvidenceBlob, Stage 47 repositories, and Stage 48 visual artifacts into one queryable,
SHA-256 verifiable evidence index with transformation & redaction lineage.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from reconx.core.execution.evidence import EvidenceManager
from reconx.core.unified_workflow.models import (
    EvidenceCategory,
    EvidenceFreshnessState,
    EvidenceTransformationRecord,
    IntegrityState,
    RedactionState,
    UnifiedEvidenceRecord,
    utc_now,
)
from reconx.core.unified_workflow.persistence import UnifiedWorkflowRepository
from reconx.core.unified_workflow.security import (
    Stage49SecurityError,
    resolve_safe_storage_file,
    sanitize_workspace_id,
    scrub_sensitive_text,
)


class UnifiedEvidenceManager:
    """Unified evidence repository indexing cross-stage observations and verifying artifact hashes."""

    def __init__(self, repo: UnifiedWorkflowRepository, *, storage_dir: Optional[Path] = None) -> None:
        self.repo = repo
        self.storage_dir = Path(storage_dir or "data/unified_evidence").resolve()
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.storage_dir, 0o700)
        except OSError:
            pass
        self.stage6_evidence = EvidenceManager()

    def store_and_index_evidence(
        self,
        *,
        workspace_id: str,
        target_scope: str,
        evidence_type: EvidenceCategory,
        source_tool: str,
        payload: Any,
        source_version: Optional[str] = None,
        canonical_entity_ref: Optional[str] = None,
        observation_ref: Optional[str] = None,
        workflow_id: Optional[str] = None,
        execution_id: Optional[str] = None,
        step_id: Optional[str] = None,
        config_snapshot: Optional[Dict[str, Any]] = None,
        confidence: float = 0.85,
        provenance: Optional[Dict[str, Any]] = None,
        related_evidence_ids: Optional[List[str]] = None,
        summary_text: str = "",
        redact: bool = True,
        actor: str = "system",
    ) -> UnifiedEvidenceRecord:
        ws = sanitize_workspace_id(workspace_id)
        raw_text = payload if isinstance(payload, str) else json.dumps(payload, indent=2, default=str)
        raw_sha = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()

        red_cnt = 0
        if redact:
            stored_text, red_cnt = scrub_sensitive_text(raw_text, redact_pii=True)
            red_state = RedactionState.REDACTED
        else:
            stored_text = raw_text
            red_state = RedactionState.UNREDACTED_RESTRICTED

        stored_bytes = stored_text.encode("utf-8")
        final_sha = hashlib.sha256(stored_bytes).hexdigest()
        rel_path = f"{ws}/{final_sha[:2]}/{final_sha}.json"
        full_path = resolve_safe_storage_file(self.storage_dir, rel_path)
        full_path.parent.mkdir(parents=True, exist_ok=True)
        if not full_path.exists():
            full_path.write_bytes(stored_bytes)

        ev = UnifiedEvidenceRecord(
            workspace_id=ws,
            evidence_type=evidence_type,
            target_scope=target_scope,
            canonical_entity_ref=canonical_entity_ref,
            observation_ref=observation_ref,
            workflow_id=workflow_id,
            execution_id=execution_id,
            step_id=step_id,
            source_tool=source_tool,
            source_version=source_version,
            config_snapshot=config_snapshot or {},
            content_sha256=final_sha,
            storage_location=rel_path,
            content_type="application/json" if not isinstance(payload, str) else "text/plain",
            size_bytes=len(stored_bytes),
            provenance=provenance or {"source_tool": source_tool, "execution_id": execution_id, "step_id": step_id},
            provenance_complete=bool(source_tool),
            confidence=confidence,
            redaction_state=red_state,
            redactions_applied=red_cnt,
            integrity_state=IntegrityState.VERIFIED,
            freshness_state=EvidenceFreshnessState.NEWLY_COLLECTED,
            related_evidence_ids=related_evidence_ids or [],
            summary_text=summary_text or stored_text[:300],
        )
        self.repo.upsert_evidence(ev)
        self.repo.insert_transformation(
            EvidenceTransformationRecord(
                evidence_id=ev.evidence_id,
                workspace_id=ws,
                operation="ingested_and_redacted" if red_cnt > 0 else "ingested",
                actor=actor,
                before_sha256=raw_sha,
                after_sha256=final_sha,
                redactions_applied=red_cnt,
                detail=f"Indexed from tool='{source_tool}' step='{step_id}'",
            )
        )
        return ev

    def sync_cross_stage_evidence(self, *, workspace_id: str, target_scope: str = "*", limit_per_table: int = 100) -> int:
        """Index existing legacy Stage 6/7/47/48 evidence records cleanly scoped to workspace and target."""
        from reconx.core.unified_workflow.planner import normalize_evidence_target

        ws = sanitize_workspace_id(workspace_id)
        norm_req = normalize_evidence_target(target_scope)
        req_host = ""
        if norm_req:
            req_type, req_val = norm_req
            if req_type == "url":
                from urllib.parse import urlsplit
                req_host = (urlsplit(req_val).hostname or "").lower()
            elif req_type == "host_port":
                req_host = req_val.split(":", 1)[0].lower()
            else:
                req_host = req_val.lower()

        def _row_matches_target(row_scope: Optional[str], row_url: Optional[str] = None) -> bool:
            if norm_req is None:
                return True
            row_norm = normalize_evidence_target(row_scope)
            if row_norm is not None:
                if row_norm == norm_req:
                    return True
                # Same host only if requested scope is a bare domain and row URL is on that exact host
                if norm_req[0] == "domain" and row_norm[0] == "url":
                    from urllib.parse import urlsplit
                    if (urlsplit(row_norm[1]).hostname or "").lower() == req_host:
                        return True
                return False
            if row_url:
                u_norm = normalize_evidence_target(row_url)
                if u_norm is not None:
                    if u_norm == norm_req:
                        return True
                    if norm_req[0] == "domain" and u_norm[0] == "url":
                        from urllib.parse import urlsplit
                        return (urlsplit(u_norm[1]).hostname or "").lower() == req_host
            return False

        indexed = 0

        # Stage 48 Visual Captures (strict workspace + target filter)
        if self.repo.table_exists("vis_captures"):
            rows = self.repo.safe_rows(
                "SELECT * FROM vis_captures WHERE workspace_id = :ws ORDER BY captured_at DESC LIMIT :l",
                {"ws": ws, "l": limit_per_table},
            )
            for r in rows:
                if not _row_matches_target(r.get("target_scope"), r.get("url")):
                    continue
                eid = f"ev_vis_{r['capture_id']}"
                row_scope = r.get("target_scope") or r.get("url")
                if not row_scope:
                    continue
                sha = hashlib.sha256(f"{r['capture_id']}:{r['url']}:{r.get('artifact_id','')}".encode()).hexdigest()
                ev = UnifiedEvidenceRecord(
                    evidence_id=eid,
                    workspace_id=ws,
                    evidence_type=EvidenceCategory.SCREENSHOT,
                    target_scope=row_scope,
                    canonical_entity_ref=r.get("canonical_page_id") or r.get("url"),
                    observation_ref=r["capture_id"],
                    source_tool="visual_intel",
                    source_version="48.1.0",
                    content_sha256=sha,
                    storage_location=None,
                    size_bytes=0,
                    provenance={"origin_table": "vis_captures", "capture_status": r.get("capture_status"), "artifact_id": r.get("artifact_id")},
                    provenance_complete=True,
                    integrity_state=IntegrityState.VERIFIED,
                    summary_text=f"Visual capture {r['capture_id']} for {r['url']} ({r.get('capture_status')})",
                )
                self.repo.upsert_evidence(ev)
                indexed += 1

        # Stage 47 Repositories (strict workspace + target filter)
        if self.repo.table_exists("repo_records"):
            rows = self.repo.safe_rows(
                "SELECT * FROM repo_records WHERE workspace_id = :ws LIMIT :l",
                {"ws": ws, "l": limit_per_table},
            )
            for r in rows:
                if not _row_matches_target(r.get("target_scope"), r.get("canonical_url")):
                    continue
                rid = r.get("repo_id") or r.get("id")
                row_scope = r.get("target_scope") or r.get("canonical_url")
                if not rid or not row_scope:
                    continue
                sha = hashlib.sha256(f"repo:{rid}:{r.get('canonical_url','')}".encode()).hexdigest()
                ev = UnifiedEvidenceRecord(
                    evidence_id=f"ev_repo_{rid}",
                    workspace_id=ws,
                    evidence_type=EvidenceCategory.REPOSITORY_METADATA,
                    target_scope=row_scope,
                    canonical_entity_ref=r.get("canonical_url") or str(rid),
                    observation_ref=str(rid),
                    source_tool="repo_intel",
                    source_version="47.1.0",
                    content_sha256=sha,
                    provenance={"origin_table": "repo_records"},
                    provenance_complete=True,
                    summary_text=f"Repository metadata record {r.get('canonical_url') or rid}",
                )
                self.repo.upsert_evidence(ev)
                indexed += 1

        # Legacy Stage 7 AttackSurfaceEvidenceLink: only index when scope is wildcard '*'
        # or the linked record metadata/node explicitly matches the requested target.
        # Never stamp the current target_scope onto another target's legacy Stage 7 links.
        if self.repo.table_exists("attack_surface_evidence_links"):
            rows = self.repo.safe_rows("SELECT * FROM attack_surface_evidence_links ORDER BY created_at DESC LIMIT :l", {"l": limit_per_table})
            for r in rows:
                evid = str(r.get("evidence_id") or r.get("id"))
                src = r.get("source_system") or ""
                meta_raw = r.get("metadata_json") or ""
                row_scope = ""
                if meta_raw:
                    try:
                        meta = json.loads(meta_raw) if isinstance(meta_raw, str) else meta_raw
                        if isinstance(meta, dict):
                            row_scope = str(meta.get("target_scope") or meta.get("target") or meta.get("domain") or "")
                    except (ValueError, TypeError):
                        row_scope = ""
                if norm_req is not None and not _row_matches_target(row_scope or None):
                    continue
                sha = hashlib.sha256(f"s7:{evid}:{src}".encode()).hexdigest()
                ev = UnifiedEvidenceRecord(
                    evidence_id=f"ev_s7_{evid[:40]}",
                    workspace_id=ws,
                    evidence_type=EvidenceCategory.NORMALIZED_OBSERVATION,
                    target_scope=row_scope or target_scope,
                    canonical_entity_ref=r.get("node_id"),
                    observation_ref=evid,
                    source_tool=src or "legacy_unknown",
                    provenance={"origin_table": "attack_surface_evidence_links", "strength": r.get("strength")},
                    provenance_complete=bool(src),
                    content_sha256=sha,
                    summary_text=f"Stage 7 link {evid} from {src or 'unspecified_legacy_source'}",
                )
                self.repo.upsert_evidence(ev)
                indexed += 1

        return indexed

    def verify_integrity(self, evidence_id: str, *, workspace_id: str = "default") -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        rows = self.repo.safe_rows("SELECT * FROM wf49_evidence_index WHERE evidence_id=:id AND workspace_id=:ws", {"id": evidence_id, "ws": ws})
        if not rows:
            return {"evidence_id": evidence_id, "status": IntegrityState.MISSING.value, "detail": "Evidence record not found."}
        row = rows[0]
        rel = row.get("storage_location")
        if not rel:
            # Metadata-only index record linking cross-stage DB entity
            return {"evidence_id": evidence_id, "status": row.get("integrity_state", IntegrityState.VERIFIED.value), "detail": "Cross-stage DB index reference."}

        try:
            fpath = resolve_safe_storage_file(self.storage_dir, rel)
        except Stage49SecurityError as exc:
            return {"evidence_id": evidence_id, "status": IntegrityState.UNREADABLE.value, "detail": str(exc)}

        if not fpath.exists():
            status = IntegrityState.MISSING
            detail = f"Artifact missing at '{rel}'."
        else:
            actual_sha = hashlib.sha256(fpath.read_bytes()).hexdigest()
            if actual_sha == row.get("content_sha256"):
                status = IntegrityState.VERIFIED
                detail = "SHA-256 matches stored manifest."
            else:
                status = IntegrityState.HASH_MISMATCH
                detail = f"Tamper/corruption detected: expected {row.get('content_sha256')}, got {actual_sha}."

        with self.repo.engine.begin() as conn:
            from sqlalchemy import text
            conn.execute(text("UPDATE wf49_evidence_index SET integrity_state=:st WHERE evidence_id=:id"), {"st": status.value, "id": evidence_id})
        self.repo.insert_transformation(
            EvidenceTransformationRecord(
                evidence_id=evidence_id,
                workspace_id=ws,
                operation=f"integrity_check:{status.value}",
                actor="evidence_manager",
                before_sha256=row.get("content_sha256"),
                detail=detail,
            )
        )
        return {"evidence_id": evidence_id, "status": status.value, "detail": detail, "expected_sha256": row.get("content_sha256")}

    def read_artifact_safe(self, evidence_id: str, *, workspace_id: str = "default") -> str:
        ws = sanitize_workspace_id(workspace_id)
        rows = self.repo.safe_rows("SELECT * FROM wf49_evidence_index WHERE evidence_id=:id AND workspace_id=:ws", {"id": evidence_id, "ws": ws})
        if not rows:
            raise Stage49SecurityError(f"Evidence '{evidence_id}' not accessible in workspace '{ws}'.")
        chk = self.verify_integrity(evidence_id, workspace_id=ws)
        if chk["status"] in (IntegrityState.MISSING.value, IntegrityState.HASH_MISMATCH.value, IntegrityState.UNREADABLE.value):
            raise Stage49SecurityError(f"Refusing corrupted/missing evidence '{evidence_id}': {chk['detail']}")
        rel = rows[0].get("storage_location")
        if not rel:
            return rows[0].get("summary_text") or ""
        fpath = resolve_safe_storage_file(self.storage_dir, rel)
        clean, _ = scrub_sensitive_text(fpath.read_text(encoding="utf-8", errors="replace"), redact_pii=True)
        return clean

    def verify_workspace(self, workspace_id: str = "default") -> Dict[str, Any]:
        rows = self.repo.list_table("wf49_evidence_index", workspace_id=workspace_id, limit=500)
        results = [self.verify_integrity(r["evidence_id"], workspace_id=workspace_id) for r in rows]
        counts: Dict[str, int] = {}
        for r in results:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        return {"total_checked": len(results), "counts": counts, "results": results}
