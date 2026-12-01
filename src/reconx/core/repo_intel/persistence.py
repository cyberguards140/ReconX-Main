"""
ReconX Stage 47 — SQLite / SQLAlchemy Persistence Layer for the 10 `repo_*` Tables.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.engine import Engine

from reconx.core.repo_intel.models import (
    BuildArtifactRecord,
    ExposureAssessmentRecord,
    PackageManifestRecord,
    RepoCorrelationRecord,
    RepoHistoryDelta,
    RepositoryRecord,
    RepositoryReference,
    new_uid,
    utc_now,
)
from reconx.core.repo_intel.security import SecretSafeRedactor, sanitize_workspace_id


def _iso(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


class RepoIntelRepository:
    """Transactional CRUD repository over Stage 47's 10 `repo_*` tables."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def upsert_repository(self, repo: RepositoryRecord) -> str:
        ws = sanitize_workspace_id(repo.workspace_id)
        safe_desc = SecretSafeRedactor.redact_text(repo.description or "") if repo.description else None
        safe_meta = json.dumps(SecretSafeRedactor.scrub_dict(repo.public_metadata), default=str)
        with self.engine.begin() as conn:
            existing = conn.execute(
                text("SELECT repo_id FROM repo_records WHERE workspace_id=:ws AND canonical_url=:cu"),
                {"ws": ws, "cu": repo.canonical_url},
            ).fetchone()
            if existing:
                rid = str(existing[0])
                conn.execute(
                    text(
                        "UPDATE repo_records SET visibility=:vis, default_branch=COALESCE(:db, default_branch), "
                        "description=COALESCE(:desc, description), language=COALESCE(:lang, language), "
                        "license_spdx=COALESCE(:lic, license_spdx), is_fork=:fork, public_metadata_json=:meta, "
                        "confidence_score=MAX(confidence_score, :conf), verification_state=:vs, "
                        "enrichment_provider=COALESCE(:ep, enrichment_provider), "
                        "last_observed_at=:loa, enriched_at=COALESCE(:ea, enriched_at) WHERE repo_id=:rid"
                    ),
                    {
                        "vis": repo.visibility.value,
                        "db": repo.default_branch,
                        "desc": safe_desc,
                        "lang": repo.language,
                        "lic": repo.license_spdx,
                        "fork": 1 if repo.is_fork else 0,
                        "meta": safe_meta,
                        "conf": float(repo.confidence_score),
                        "vs": repo.verification_state.value,
                        "ep": repo.enrichment_provider,
                        "loa": _iso(repo.last_observed_at),
                        "ea": _iso(repo.enriched_at),
                        "rid": rid,
                    },
                )
                repo.repo_id = rid
                return rid
            conn.execute(
                text(
                    "INSERT INTO repo_records (repo_id, canonical_id, workspace_id, target_scope, platform, namespace, "
                    "repo_name, canonical_url, original_url, visibility, default_branch, description, language, license_spdx, "
                    "is_fork, public_metadata_json, confidence_score, verification_state, enrichment_provider, "
                    "first_observed_at, last_observed_at, enriched_at) "
                    "VALUES (:repo_id, :canonical_id, :workspace_id, :target_scope, :platform, :namespace, :repo_name, "
                    ":canonical_url, :original_url, :visibility, :default_branch, :description, :language, :license_spdx, "
                    ":is_fork, :public_metadata_json, :confidence_score, :verification_state, :enrichment_provider, "
                    ":first_observed_at, :last_observed_at, :enriched_at)"
                ),
                {
                    "repo_id": repo.repo_id,
                    "canonical_id": repo.canonical_id,
                    "workspace_id": ws,
                    "target_scope": repo.target_scope,
                    "platform": repo.platform.value,
                    "namespace": repo.namespace,
                    "repo_name": repo.repo_name,
                    "canonical_url": repo.canonical_url,
                    "original_url": SecretSafeRedactor.redact_text(repo.original_url),
                    "visibility": repo.visibility.value,
                    "default_branch": repo.default_branch,
                    "description": safe_desc,
                    "language": repo.language,
                    "license_spdx": repo.license_spdx,
                    "is_fork": 1 if repo.is_fork else 0,
                    "public_metadata_json": safe_meta,
                    "confidence_score": float(repo.confidence_score),
                    "verification_state": repo.verification_state.value,
                    "enrichment_provider": repo.enrichment_provider,
                    "first_observed_at": _iso(repo.first_observed_at),
                    "last_observed_at": _iso(repo.last_observed_at),
                    "enriched_at": _iso(repo.enriched_at),
                },
            )
            return repo.repo_id

    def insert_references(self, refs: List[RepositoryReference]) -> int:
        if not refs:
            return 0
        with self.engine.begin() as conn:
            for r in refs:
                conn.execute(
                    text(
                        "INSERT OR IGNORE INTO repo_references (ref_id, repo_id, workspace_id, target_scope, reference_type, "
                        "platform, original_reference, normalized_reference, branch_or_tag, commit_sha, subpath, source_url, "
                        "source_asset_id, extraction_context, discovery_method, evidence_ref, confidence_score, "
                        "verification_state, observed_at, collected_at) "
                        "VALUES (:ref_id, :repo_id, :workspace_id, :target_scope, :reference_type, :platform, :orig, :norm, "
                        ":branch, :sha, :subpath, :src_url, :asset_id, :ctx, :method, :ev_ref, :conf, :vs, :obs, :col)"
                    ),
                    {
                        "ref_id": r.ref_id,
                        "repo_id": r.repo_id,
                        "workspace_id": sanitize_workspace_id(r.workspace_id),
                        "target_scope": r.target_scope,
                        "reference_type": r.reference_type.value,
                        "platform": r.platform.value,
                        "orig": SecretSafeRedactor.redact_text(r.original_reference)[:2000],
                        "norm": SecretSafeRedactor.redact_text(r.normalized_reference)[:1000],
                        "branch": r.branch_or_tag,
                        "sha": r.commit_sha,
                        "subpath": r.subpath,
                        "src_url": SecretSafeRedactor.redact_text(r.source_url)[:2000],
                        "asset_id": r.source_asset_id,
                        "ctx": SecretSafeRedactor.redact_text(r.extraction_context)[:500],
                        "method": r.discovery_method,
                        "ev_ref": r.evidence_ref,
                        "conf": float(r.confidence_score),
                        "vs": r.verification_state.value,
                        "obs": _iso(r.observed_at),
                        "col": _iso(r.collected_at),
                    },
                )
        return len(refs)

    def insert_manifests_and_deps(self, manifests: List[PackageManifestRecord]) -> int:
        total_deps = 0
        with self.engine.begin() as conn:
            for m in manifests:
                ws = sanitize_workspace_id(m.workspace_id)
                conn.execute(
                    text(
                        "INSERT OR REPLACE INTO repo_manifests (manifest_id, workspace_id, target_scope, repo_id, source_url, "
                        "manifest_format, package_manager, ecosystem, is_lockfile, declared_count, locked_count, "
                        "repo_url_extracted, license_spdx, raw_summary_json, observed_at, collected_at) "
                        "VALUES (:mid, :ws, :ts, :rid, :surl, :fmt, :pm, :eco, :lock, :dc, :lc, :rurl, :lic, :raw, :obs, :col)"
                    ),
                    {
                        "mid": m.manifest_id,
                        "ws": ws,
                        "ts": m.target_scope,
                        "rid": m.repo_id,
                        "surl": SecretSafeRedactor.redact_text(m.source_url)[:2000],
                        "fmt": m.manifest_format,
                        "pm": m.package_manager,
                        "eco": m.ecosystem.value,
                        "lock": 1 if m.is_lockfile else 0,
                        "dc": int(m.declared_count),
                        "lc": int(m.locked_count),
                        "rurl": m.repo_url_extracted,
                        "lic": m.license_spdx,
                        "raw": json.dumps(SecretSafeRedactor.scrub_dict(m.raw_summary), default=str),
                        "obs": _iso(m.observed_at),
                        "col": _iso(m.collected_at),
                    },
                )
                for d in m.dependencies:
                    total_deps += 1
                    conn.execute(
                        text(
                            "INSERT OR REPLACE INTO repo_dependencies (dep_id, manifest_id, workspace_id, target_scope, "
                            "repo_id, ecosystem, package_name, version_constraint, resolved_version, dependency_state, "
                            "dependency_category, is_direct, license_spdx, source_repo_url, registry_url, observed_at) "
                            "VALUES (:did, :mid, :ws, :ts, :rid, :eco, :pname, :vc, :rv, :ds, :dc, :idir, :lic, :sru, :ru, :obs)"
                        ),
                        {
                            "did": d.dep_id,
                            "mid": m.manifest_id,
                            "ws": ws,
                            "ts": m.target_scope,
                            "rid": d.repo_id or m.repo_id,
                            "eco": d.ecosystem.value,
                            "pname": d.package_name,
                            "vc": d.version_constraint,
                            "rv": d.resolved_version,
                            "ds": d.dependency_state.value,
                            "dc": d.dependency_category.value,
                            "idir": 1 if d.is_direct else 0,
                            "lic": d.license_spdx,
                            "sru": d.source_repo_url,
                            "ru": d.registry_url,
                            "obs": _iso(d.observed_at),
                        },
                    )
        return total_deps

    def insert_build_artifacts(self, arts: List[BuildArtifactRecord]) -> int:
        if not arts:
            return 0
        with self.engine.begin() as conn:
            for a in arts:
                conn.execute(
                    text(
                        "INSERT OR IGNORE INTO repo_build_artifacts (art_id, workspace_id, target_scope, repo_id, "
                        "artifact_category, build_tool, source_url, sourcemap_url, sourcemap_fetched, revision_sha, "
                        "bundler_metadata_json, confidence_score, observed_at) "
                        "VALUES (:aid, :ws, :ts, :rid, :cat, :bt, :surl, :smurl, :smf, :sha, :meta, :conf, :obs)"
                    ),
                    {
                        "aid": a.art_id,
                        "ws": sanitize_workspace_id(a.workspace_id),
                        "ts": a.target_scope,
                        "rid": a.repo_id,
                        "cat": a.artifact_category.value,
                        "bt": a.build_tool,
                        "surl": SecretSafeRedactor.redact_text(a.source_url)[:2000],
                        "smurl": SecretSafeRedactor.redact_text(a.sourcemap_url) if a.sourcemap_url else None,
                        "smf": 1 if a.sourcemap_fetched else 0,
                        "sha": a.revision_sha,
                        "meta": json.dumps(SecretSafeRedactor.scrub_dict(a.bundler_metadata), default=str),
                        "conf": float(a.confidence_score),
                        "obs": _iso(a.observed_at),
                    },
                )
        return len(arts)

    def insert_exposures(self, exps: List[ExposureAssessmentRecord]) -> int:
        if not exps:
            return 0
        with self.engine.begin() as conn:
            for e in exps:
                conn.execute(
                    text(
                        "INSERT OR IGNORE INTO repo_exposure_assessments (exp_id, workspace_id, target_scope, repo_id, "
                        "artifact_type, source_location, exposure_classification, data_classification, confidence_score, "
                        "verification_status, secret_fingerprint, redacted_snippet, recommended_action, assessed_at) "
                        "VALUES (:eid, :ws, :ts, :rid, :atype, :sloc, :ecls, :dcls, :conf, :vs, :fp, :snip, :act, :at)"
                    ),
                    {
                        "eid": e.exp_id,
                        "ws": sanitize_workspace_id(e.workspace_id),
                        "ts": e.target_scope,
                        "rid": e.repo_id,
                        "atype": e.artifact_type,
                        "sloc": SecretSafeRedactor.redact_text(e.source_location)[:2000],
                        "ecls": e.exposure_classification.value,
                        "dcls": e.data_classification.value,
                        "conf": float(e.confidence_score),
                        "vs": e.verification_status,
                        "fp": e.secret_fingerprint,
                        "snip": SecretSafeRedactor.redact_text(e.redacted_snippet)[:500],
                        "act": e.recommended_action,
                        "at": _iso(e.assessed_at),
                    },
                )
        return len(exps)

    def insert_correlations(self, corrs: List[RepoCorrelationRecord]) -> int:
        if not corrs:
            return 0
        with self.engine.begin() as conn:
            for c in corrs:
                conn.execute(
                    text(
                        "INSERT OR IGNORE INTO repo_correlations (rcorr_id, workspace_id, target_scope, repo_id, "
                        "entity_canonical_id, entity_type, entity_value, relationship_type, evidence_kind, "
                        "confidence_score, source_count, explanation, created_at) "
                        "VALUES (:cid, :ws, :ts, :rid, :ecid, :etype, :eval, :rtype, :ev, :conf, :sc, :expl, :cat)"
                    ),
                    {
                        "cid": c.rcorr_id,
                        "ws": sanitize_workspace_id(c.workspace_id),
                        "ts": c.target_scope,
                        "rid": c.repo_id,
                        "ecid": c.entity_canonical_id,
                        "etype": c.entity_type,
                        "eval": SecretSafeRedactor.redact_text(c.entity_value)[:1000],
                        "rtype": c.relationship_type,
                        "ev": c.evidence_kind.value,
                        "conf": float(c.confidence_score),
                        "sc": int(c.source_count),
                        "expl": SecretSafeRedactor.redact_text(c.explanation),
                        "cat": _iso(c.created_at),
                    },
                )
        return len(corrs)

    def insert_history_events(self, events: List[RepoHistoryDelta]) -> int:
        if not events:
            return 0
        with self.engine.begin() as conn:
            for ev in events:
                conn.execute(
                    text(
                        "INSERT OR IGNORE INTO repo_history_events (rhist_id, workspace_id, target_scope, repo_id, "
                        "event_type, previous_value, new_value, change_summary, confidence_score, recorded_at) "
                        "VALUES (:hid, :ws, :ts, :rid, :et, :pv, :nv, :cs, :conf, :rat)"
                    ),
                    {
                        "hid": ev.rhist_id,
                        "ws": sanitize_workspace_id(ev.workspace_id),
                        "ts": ev.target_scope,
                        "rid": ev.repo_id,
                        "et": ev.event_type,
                        "pv": SecretSafeRedactor.redact_text(ev.previous_value or "") if ev.previous_value else None,
                        "nv": SecretSafeRedactor.redact_text(ev.new_value or "") if ev.new_value else None,
                        "cs": SecretSafeRedactor.redact_text(ev.change_summary),
                        "conf": float(ev.confidence_score),
                        "rat": _iso(ev.recorded_at),
                    },
                )
        return len(events)

    def record_job(self, *, job_id: str, workspace_id: str, target_scope: str, profile: str, status: str, dry_run: bool, config: Dict[str, Any], counts: Dict[str, int]) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO repo_jobs (job_id, workspace_id, target_scope, profile, status, dry_run, config_json, "
                    "refs_discovered, manifests_parsed, dependencies_extracted, exposures_classified, errors_count, started_at, completed_at) "
                    "VALUES (:jid, :ws, :ts, :prof, :st, :dr, :cfg, :refs, :mans, :deps, :exps, :errs, :sa, :ca)"
                ),
                {
                    "jid": job_id,
                    "ws": sanitize_workspace_id(workspace_id),
                    "ts": target_scope,
                    "prof": profile,
                    "st": status,
                    "dr": 1 if dry_run else 0,
                    "cfg": json.dumps(SecretSafeRedactor.scrub_dict(config), default=str),
                    "refs": counts.get("refs", 0),
                    "mans": counts.get("manifests", 0),
                    "deps": counts.get("deps", 0),
                    "exps": counts.get("exposures", 0),
                    "errs": counts.get("errors", 0),
                    "sa": _iso(utc_now()),
                    "ca": _iso(utc_now()),
                },
            )

    def log_audit(self, *, workspace_id: str, action: str, actor: str = "system", target_ref: Optional[str] = None, detail: str = "") -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO repo_audit_logs (raud_id, workspace_id, action, actor, target_ref, detail, recorded_at) "
                    "VALUES (:aid, :ws, :act, :actor, :tref, :det, :rat)"
                ),
                {
                    "aid": new_uid("raud"),
                    "ws": sanitize_workspace_id(workspace_id),
                    "act": action,
                    "actor": actor,
                    "tref": target_ref,
                    "det": SecretSafeRedactor.redact_text(detail)[:500],
                    "rat": _iso(utc_now()),
                },
            )

    def list_repositories(self, *, workspace_id: str = "default", platform: Optional[str] = None, visibility: Optional[str] = None, target_scope: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        q = "SELECT repo_id, canonical_id, workspace_id, target_scope, platform, namespace, repo_name, canonical_url, original_url, visibility, default_branch, description, language, license_spdx, is_fork, public_metadata_json, confidence_score, verification_state, enrichment_provider, first_observed_at, last_observed_at, enriched_at FROM repo_records WHERE workspace_id=:ws"
        params: Dict[str, Any] = {"ws": ws, "lim": int(limit)}
        if platform:
            q += " AND platform=:plat"
            params["plat"] = platform
        if visibility:
            q += " AND visibility=:vis"
            params["vis"] = visibility
        if target_scope and target_scope != "all":
            q += " AND target_scope=:ts"
            params["ts"] = target_scope
        q += " ORDER BY last_observed_at DESC LIMIT :lim"
        with self.engine.connect() as conn:
            rows = conn.execute(text(q), params).mappings().all()
        out: List[Dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["is_fork"] = bool(d.get("is_fork"))
            try:
                d["public_metadata"] = json.loads(d.pop("public_metadata_json", "{}") or "{}")
            except Exception:
                d["public_metadata"] = {}
            out.append(d)
        return out

    def list_table(self, table_name: str, *, workspace_id: str = "default", repo_id: Optional[str] = None, limit: int = 250) -> List[Dict[str, Any]]:
        allowed = {
            "repo_references", "repo_manifests", "repo_dependencies",
            "repo_build_artifacts", "repo_exposure_assessments",
            "repo_correlations", "repo_history_events", "repo_jobs", "repo_audit_logs",
        }
        if table_name not in allowed:
            raise ValueError(f"Invalid table '{table_name}'")
        ws = sanitize_workspace_id(workspace_id)
        q = f"SELECT * FROM {table_name} WHERE workspace_id=:ws"
        params: Dict[str, Any] = {"ws": ws, "lim": int(limit)}
        if repo_id and table_name not in ("repo_jobs", "repo_audit_logs"):
            q += " AND repo_id=:rid"
            params["rid"] = repo_id
        q += " LIMIT :lim"
        with self.engine.connect() as conn:
            return [dict(r) for r in conn.execute(text(q), params).mappings().all()]
