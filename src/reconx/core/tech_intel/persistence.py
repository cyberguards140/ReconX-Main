"""
ReconX Stage 38 — SQLite Persistence Repository Across 11 `tech_intel_*` Tables.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    delete,
    desc,
    select,
)
from sqlalchemy.engine import Engine

from reconx.core.database.session import sync_engine
from reconx.core.tech_intel.models import (
    FalsePositiveOverride,
    TechChangeRecord,
    TechIntelSession,
    TechRule,
)


TECH_METADATA = MetaData()

t_sessions = Table(
    "tech_intel_sessions",
    TECH_METADATA,
    Column("session_id", String(64), primary_key=True),
    Column("target", String(512), nullable=False),
    Column("profile", String(64), nullable=False),
    Column("status", String(32), nullable=False),
    Column("rule_catalogue_version", String(32), nullable=False),
    Column("total_technologies", Integer, nullable=False),
    Column("total_evidence", Integer, nullable=False),
    Column("total_versions", Integer, nullable=False),
    Column("conflicting_count", Integer, nullable=False),
    Column("false_positive_count", Integer, nullable=False),
    Column("unknown_count", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
    Column("config_json", Text, nullable=True),
    Column("metrics_json", Text, nullable=True),
)

t_catalogue = Table(
    "tech_intel_catalogue",
    TECH_METADATA,
    Column("tech_id", String(128), primary_key=True),
    Column("canonical_name", String(256), nullable=False),
    Column("vendor", String(256), nullable=True),
    Column("category", String(64), nullable=False),
    Column("aliases_json", Text, nullable=True),
    Column("description", Text, nullable=True),
    Column("website", String(512), nullable=True),
    Column("is_builtin", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_rules = Table(
    "tech_intel_rules",
    TECH_METADATA,
    Column("rule_id", String(128), primary_key=True),
    Column("rule_name", String(256), nullable=False),
    Column("tech_id", String(128), nullable=False),
    Column("technology_name", String(256), nullable=False),
    Column("category", String(64), nullable=False),
    Column("vendor", String(256), nullable=True),
    Column("evidence_source", String(64), nullable=False),
    Column("matching_method", String(64), nullable=False),
    Column("pattern", Text, nullable=False),
    Column("version_pattern", Text, nullable=True),
    Column("confidence_weight", Float, nullable=False),
    Column("priority", Integer, nullable=False),
    Column("rule_version", String(32), nullable=False),
    Column("enabled", Boolean, nullable=False),
    Column("is_builtin", Boolean, nullable=False),
    Column("false_positive_notes", Text, nullable=True),
    Column("documentation", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_detections = Table(
    "tech_intel_detections",
    TECH_METADATA,
    Column("detection_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("tech_id", String(128), nullable=False),
    Column("canonical_name", String(256), nullable=False),
    Column("vendor", String(256), nullable=True),
    Column("category", String(64), nullable=False),
    Column("application", String(512), nullable=False),
    Column("app_id", String(64), nullable=True),
    Column("scope_level", String(64), nullable=False),
    Column("detection_state", String(64), nullable=False),
    Column("confidence", Float, nullable=False),
    Column("confidence_explanation", Text, nullable=True),
    Column("version_summary", String(256), nullable=True),
    Column("has_conflict", Boolean, nullable=False),
    Column("is_false_positive", Boolean, nullable=False),
    Column("is_third_party", Boolean, nullable=False),
    Column("rule_version", String(32), nullable=False),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

t_evidence = Table(
    "tech_intel_evidence",
    TECH_METADATA,
    Column("evidence_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("detection_id", String(64), ForeignKey("tech_intel_detections.detection_id", ondelete="CASCADE"), nullable=False),
    Column("rule_id", String(128), nullable=False),
    Column("rule_version", String(32), nullable=False),
    Column("source_stage", String(64), nullable=False),
    Column("evidence_source", String(64), nullable=False),
    Column("matching_method", String(64), nullable=False),
    Column("source_location", Text, nullable=False),
    Column("matched_pattern", Text, nullable=False),
    Column("raw_excerpt_redacted", Text, nullable=True),
    Column("confidence_contribution", Float, nullable=False),
    Column("is_rejected", Boolean, nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False),
)

t_versions = Table(
    "tech_intel_versions",
    TECH_METADATA,
    Column("version_rec_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("detection_id", String(64), ForeignKey("tech_intel_detections.detection_id", ondelete="CASCADE"), nullable=False),
    Column("tech_id", String(128), nullable=False),
    Column("original_version", String(128), nullable=True),
    Column("normalized_version", String(128), nullable=True),
    Column("extraction_method", String(64), nullable=False),
    Column("version_precision", String(64), nullable=False),
    Column("confidence", Float, nullable=False),
    Column("source_stage", String(64), nullable=False),
    Column("source_location", Text, nullable=True),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

t_associations = Table(
    "tech_intel_associations",
    TECH_METADATA,
    Column("assoc_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("detection_id", String(64), ForeignKey("tech_intel_detections.detection_id", ondelete="CASCADE"), nullable=False),
    Column("scope_level", String(64), nullable=False),
    Column("entity_id", String(128), nullable=False),
    Column("entity_label", String(512), nullable=False),
    Column("app_origin", String(512), nullable=True),
    Column("page_url", Text, nullable=True),
    Column("asset_url", Text, nullable=True),
    Column("endpoint_path", Text, nullable=True),
    Column("confidence", Float, nullable=False),
)

t_fp = Table(
    "tech_intel_false_positives",
    TECH_METADATA,
    Column("override_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=True),
    Column("detection_id", String(64), nullable=True),
    Column("rule_id", String(128), nullable=True),
    Column("tech_id", String(128), nullable=True),
    Column("override_action", String(64), nullable=False),
    Column("corrected_tech_name", String(256), nullable=True),
    Column("corrected_category", String(64), nullable=True),
    Column("adjusted_confidence", Float, nullable=True),
    Column("reason", Text, nullable=False),
    Column("reviewer_note", Text, nullable=True),
    Column("created_by", String(128), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_conflicts = Table(
    "tech_intel_conflicts",
    TECH_METADATA,
    Column("conflict_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("detection_id", String(64), ForeignKey("tech_intel_detections.detection_id", ondelete="CASCADE"), nullable=False),
    Column("tech_id", String(128), nullable=False),
    Column("conflict_kind", String(64), nullable=False),
    Column("detail_a", Text, nullable=False),
    Column("detail_b", Text, nullable=False),
    Column("resolution_note", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_snapshots = Table(
    "tech_intel_snapshots",
    TECH_METADATA,
    Column("snapshot_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("target", String(512), nullable=False),
    Column("canonical_key", String(128), nullable=False),
    Column("rule_catalogue_version", String(32), nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("total_technologies", Integer, nullable=False),
    Column("digest_json", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_changes = Table(
    "tech_intel_changes",
    TECH_METADATA,
    Column("change_id", String(64), primary_key=True),
    Column("baseline_snapshot_id", String(64), nullable=False),
    Column("current_snapshot_id", String(64), nullable=False),
    Column("target", String(512), nullable=False),
    Column("subject_identity", String(512), nullable=False),
    Column("change_type", String(64), nullable=False),
    Column("field_changed", String(128), nullable=False),
    Column("before_summary", Text, nullable=True),
    Column("after_summary", Text, nullable=True),
    Column("rule_version_changed", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)


class TechIntelRepository:
    """FK-safe batched SQLite repository across all 11 `tech_intel_*` tables."""

    def __init__(self, db_url: Optional[str] = None, engine: Optional[Engine] = None) -> None:
        if engine is not None:
            self._engine = engine
        elif db_url:
            from sqlalchemy import create_engine

            self._engine = create_engine(db_url)
        else:
            self._engine = sync_engine
        self._tables_ready = False

    def _ensure_tables(self) -> None:
        if not self._tables_ready:
            TECH_METADATA.create_all(self._engine, checkfirst=True)
            self._tables_ready = True

    def save_session(self, session: TechIntelSession) -> None:
        self._ensure_tables()
        c = session.summary_counts
        with self._engine.begin() as conn:
            for tbl in (t_snapshots, t_conflicts, t_fp, t_associations, t_versions, t_evidence, t_detections):
                conn.execute(delete(tbl).where(tbl.c.session_id == session.session_id))
            conn.execute(delete(t_sessions).where(t_sessions.c.session_id == session.session_id))

            conn.execute(
                t_sessions.insert(),
                dict(
                    session_id=session.session_id,
                    target=session.target,
                    profile=session.profile,
                    status=session.status,
                    rule_catalogue_version=session.rule_catalogue_version,
                    total_technologies=c["total_technologies"],
                    total_evidence=c["total_evidence"],
                    total_versions=c["total_versions"],
                    conflicting_count=c["conflicting_count"],
                    false_positive_count=c["false_positive_count"],
                    unknown_count=c["unknown_count"],
                    created_at=session.created_at,
                    completed_at=session.completed_at,
                    config_json=session.config.model_dump_json(),
                    metrics_json=json.dumps(session.graph_metrics),
                ),
            )

            # Upsert catalogue entries cleanly
            if session.catalogue_entries:
                existing_ids = {r[0] for r in conn.execute(select(t_catalogue.c.tech_id)).fetchall()}
                new_cat = [
                    dict(
                        tech_id=cat.tech_id,
                        canonical_name=cat.canonical_name,
                        vendor=cat.vendor,
                        category=cat.category.value,
                        aliases_json=json.dumps(cat.aliases),
                        description=cat.description,
                        website=cat.website,
                        is_builtin=cat.is_builtin,
                        created_at=cat.created_at,
                    )
                    for cat in session.catalogue_entries
                    if cat.tech_id not in existing_ids
                ]
                if new_cat:
                    conn.execute(t_catalogue.insert(), new_cat)

            det_ids = {d.detection_id for d in session.detections}
            if session.detections:
                conn.execute(
                    t_detections.insert(),
                    [
                        dict(
                            detection_id=d.detection_id,
                            session_id=session.session_id,
                            tech_id=d.tech_id,
                            canonical_name=d.canonical_name,
                            vendor=d.vendor,
                            category=d.category.value,
                            application=d.application,
                            app_id=d.app_id,
                            scope_level=d.scope_level.value,
                            detection_state=d.detection_state.value,
                            confidence=d.confidence,
                            confidence_explanation=d.confidence_explanation,
                            version_summary=d.version_summary,
                            has_conflict=d.has_conflict,
                            is_false_positive=d.is_false_positive,
                            is_third_party=d.is_third_party,
                            rule_version=d.rule_version,
                            first_seen=d.first_seen,
                            last_seen=d.last_seen,
                        )
                        for d in session.detections
                    ],
                )

            ev_rows = []
            ver_rows = []
            assoc_rows = []
            for d in session.detections:
                if d.detection_id not in det_ids:
                    continue
                for e in d.evidence_records:
                    ev_rows.append(
                        dict(
                            evidence_id=e.evidence_id,
                            session_id=session.session_id,
                            detection_id=d.detection_id,
                            rule_id=e.rule_id,
                            rule_version=e.rule_version,
                            source_stage=e.source_stage,
                            evidence_source=e.evidence_source.value,
                            matching_method=e.matching_method.value,
                            source_location=e.source_location,
                            matched_pattern=e.matched_pattern,
                            raw_excerpt_redacted=e.raw_excerpt_redacted,
                            confidence_contribution=e.confidence_contribution,
                            is_rejected=e.is_rejected,
                            observed_at=e.observed_at,
                        )
                    )
                for v in d.version_candidates:
                    ver_rows.append(
                        dict(
                            version_rec_id=v.version_rec_id,
                            session_id=session.session_id,
                            detection_id=d.detection_id,
                            tech_id=v.tech_id,
                            original_version=v.original_version,
                            normalized_version=v.normalized_version,
                            extraction_method=v.extraction_method,
                            version_precision=v.version_precision.value,
                            confidence=v.confidence,
                            source_stage=v.source_stage,
                            source_location=v.source_location,
                            first_seen=v.first_seen,
                            last_seen=v.last_seen,
                        )
                    )
                for a in d.scope_associations:
                    assoc_rows.append(
                        dict(
                            assoc_id=a.assoc_id,
                            session_id=session.session_id,
                            detection_id=d.detection_id,
                            scope_level=a.scope_level.value,
                            entity_id=a.entity_id,
                            entity_label=a.entity_label,
                            app_origin=a.app_origin,
                            page_url=a.page_url,
                            asset_url=a.asset_url,
                            endpoint_path=a.endpoint_path,
                            confidence=a.confidence,
                        )
                    )
            if ev_rows:
                conn.execute(t_evidence.insert(), ev_rows)
            if ver_rows:
                conn.execute(t_versions.insert(), ver_rows)
            if assoc_rows:
                conn.execute(t_associations.insert(), assoc_rows)

            conf_rows = [
                dict(
                    conflict_id=cf.conflict_id,
                    session_id=session.session_id,
                    detection_id=cf.detection_id,
                    tech_id=cf.tech_id,
                    conflict_kind=cf.conflict_kind.value,
                    detail_a=cf.detail_a,
                    detail_b=cf.detail_b,
                    resolution_note=cf.resolution_note,
                    created_at=cf.created_at,
                )
                for cf in session.conflicts
                if cf.detection_id in det_ids
            ]
            if conf_rows:
                conn.execute(t_conflicts.insert(), conf_rows)

            if session.false_positives:
                conn.execute(
                    t_fp.insert(),
                    [
                        dict(
                            override_id=fp.override_id,
                            session_id=session.session_id,
                            detection_id=fp.detection_id,
                            rule_id=fp.rule_id,
                            tech_id=fp.tech_id,
                            override_action=fp.override_action.value,
                            corrected_tech_name=fp.corrected_tech_name,
                            corrected_category=fp.corrected_category.value if fp.corrected_category else None,
                            adjusted_confidence=fp.adjusted_confidence,
                            reason=fp.reason,
                            reviewer_note=fp.reviewer_note,
                            created_by=fp.created_by,
                            created_at=fp.created_at,
                        )
                        for fp in session.false_positives
                    ],
                )

            if session.snapshots:
                conn.execute(
                    t_snapshots.insert(),
                    [
                        dict(
                            snapshot_id=s.snapshot_id,
                            session_id=session.session_id,
                            target=s.target,
                            canonical_key=s.canonical_key,
                            rule_catalogue_version=s.rule_catalogue_version,
                            content_sha256=s.content_sha256,
                            total_technologies=s.total_technologies,
                            digest_json=json.dumps(s.digest),
                            created_at=s.created_at,
                        )
                        for s in session.snapshots
                    ],
                )

    def save_rules(self, rules: List[TechRule]) -> None:
        if not rules:
            return
        self._ensure_tables()
        from datetime import datetime, timezone

        with self._engine.begin() as conn:
            existing = {r[0] for r in conn.execute(select(t_rules.c.rule_id)).fetchall()}
            rows = [
                dict(
                    rule_id=r.rule_id,
                    rule_name=r.rule_name,
                    tech_id=r.tech_id,
                    technology_name=r.technology_name,
                    category=r.category.value,
                    vendor=r.vendor,
                    evidence_source=r.evidence_source.value,
                    matching_method=r.matching_method.value,
                    pattern=r.pattern,
                    version_pattern=r.version_pattern,
                    confidence_weight=r.confidence_weight,
                    priority=r.priority,
                    rule_version=r.rule_version,
                    enabled=r.enabled,
                    is_builtin=r.is_builtin,
                    false_positive_notes=r.false_positive_notes,
                    documentation=r.documentation,
                    created_at=datetime.now(timezone.utc),
                )
                for r in rules
                if r.rule_id not in existing
            ]
            if rows:
                conn.execute(t_rules.insert(), rows)

    def save_changes(self, changes: List[TechChangeRecord]) -> None:
        if not changes:
            return
        self._ensure_tables()
        with self._engine.begin() as conn:
            conn.execute(
                t_changes.insert(),
                [
                    dict(
                        change_id=ch.change_id,
                        baseline_snapshot_id=ch.baseline_snapshot_id,
                        current_snapshot_id=ch.current_snapshot_id,
                        target=ch.target,
                        subject_identity=ch.subject_identity,
                        change_type=ch.change_type.value,
                        field_changed=ch.field_changed,
                        before_summary=ch.before_summary,
                        after_summary=ch.after_summary,
                        rule_version_changed=ch.rule_version_changed,
                        created_at=ch.created_at,
                    )
                    for ch in changes
                ],
            )

    def list_sessions_rows(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        self._ensure_tables()
        with self._engine.connect() as conn:
            rows = conn.execute(
                select(t_sessions).order_by(desc(t_sessions.c.created_at)).limit(limit).offset(offset)
            ).mappings()
            return [dict(r) for r in rows]

    def load_session(self, session_id: str) -> Optional[TechIntelSession]:
        """Reconstruct a full persisted `TechIntelSession` from SQLite tables."""
        self._ensure_tables()
        from reconx.core.tech_intel.models import (
            ConflictKind,
            FalsePositiveAction,
            RuleMatchingMethod,
            TechCategory,
            TechConflictRecord,
            TechDetectionRecord,
            TechDetectionState,
            TechEvidenceRecord,
            TechEvidenceSource,
            TechIdentity,
            TechIntelConfig,
            TechScopeAssociation,
            TechScopeLevel,
            TechSnapshot,
            TechVersionRecord,
            VersionPrecision,
        )

        with self._engine.connect() as conn:
            srow = conn.execute(select(t_sessions).where(t_sessions.c.session_id == session_id)).mappings().first()
            if not srow:
                return None

            drows = conn.execute(select(t_detections).where(t_detections.c.session_id == session_id)).mappings().all()
            erows = conn.execute(select(t_evidence).where(t_evidence.c.session_id == session_id)).mappings().all()
            vrows = conn.execute(select(t_versions).where(t_versions.c.session_id == session_id)).mappings().all()
            arows = conn.execute(select(t_associations).where(t_associations.c.session_id == session_id)).mappings().all()
            crows = conn.execute(select(t_conflicts).where(t_conflicts.c.session_id == session_id)).mappings().all()
            frows = conn.execute(select(t_fp).where(t_fp.c.session_id == session_id)).mappings().all()
            snrows = conn.execute(select(t_snapshots).where(t_snapshots.c.session_id == session_id)).mappings().all()

            cat_ids = {r["tech_id"] for r in drows}
            cat_entries: List[TechIdentity] = []
            if cat_ids:
                for cr in conn.execute(select(t_catalogue).where(t_catalogue.c.tech_id.in_(list(cat_ids)))).mappings():
                    cat_entries.append(
                        TechIdentity(
                            tech_id=cr["tech_id"],
                            canonical_name=cr["canonical_name"],
                            vendor=cr["vendor"] or "Independent",
                            category=TechCategory(cr["category"]),
                            aliases=json.loads(cr["aliases_json"] or "[]"),
                            description=cr["description"] or "",
                            website=cr["website"],
                            is_builtin=bool(cr["is_builtin"]),
                            created_at=cr["created_at"],
                        )
                    )

        ev_by_det: Dict[str, List[TechEvidenceRecord]] = {}
        for er in erows:
            ev_by_det.setdefault(er["detection_id"], []).append(
                TechEvidenceRecord(
                    evidence_id=er["evidence_id"],
                    session_id=er["session_id"],
                    detection_id=er["detection_id"],
                    rule_id=er["rule_id"],
                    rule_version=er["rule_version"],
                    source_stage=er["source_stage"],
                    evidence_source=TechEvidenceSource(er["evidence_source"]),
                    matching_method=RuleMatchingMethod(er["matching_method"]),
                    source_location=er["source_location"],
                    matched_pattern=er["matched_pattern"],
                    raw_excerpt_redacted=er["raw_excerpt_redacted"],
                    confidence_contribution=float(er["confidence_contribution"]),
                    is_rejected=bool(er["is_rejected"]),
                    observed_at=er["observed_at"],
                )
            )

        ver_by_det: Dict[str, List[TechVersionRecord]] = {}
        for vr in vrows:
            ver_by_det.setdefault(vr["detection_id"], []).append(
                TechVersionRecord(
                    version_rec_id=vr["version_rec_id"],
                    session_id=vr["session_id"],
                    detection_id=vr["detection_id"],
                    tech_id=vr["tech_id"],
                    original_version=vr["original_version"],
                    normalized_version=vr["normalized_version"],
                    extraction_method=vr["extraction_method"],
                    version_precision=VersionPrecision(vr["version_precision"]),
                    confidence=float(vr["confidence"]),
                    source_stage=vr["source_stage"],
                    source_location=vr["source_location"],
                    first_seen=vr["first_seen"],
                    last_seen=vr["last_seen"],
                )
            )

        assoc_by_det: Dict[str, List[TechScopeAssociation]] = {}
        for ar in arows:
            assoc_by_det.setdefault(ar["detection_id"], []).append(
                TechScopeAssociation(
                    assoc_id=ar["assoc_id"],
                    session_id=ar["session_id"],
                    detection_id=ar["detection_id"],
                    scope_level=TechScopeLevel(ar["scope_level"]),
                    entity_id=ar["entity_id"],
                    entity_label=ar["entity_label"],
                    app_origin=ar["app_origin"],
                    page_url=ar["page_url"],
                    asset_url=ar["asset_url"],
                    endpoint_path=ar["endpoint_path"],
                    confidence=float(ar["confidence"]),
                )
            )

        conflicts = [
            TechConflictRecord(
                conflict_id=cr["conflict_id"],
                session_id=cr["session_id"],
                detection_id=cr["detection_id"],
                tech_id=cr["tech_id"],
                conflict_kind=ConflictKind(cr["conflict_kind"]),
                detail_a=cr["detail_a"],
                detail_b=cr["detail_b"],
                resolution_note=cr["resolution_note"],
                created_at=cr["created_at"],
            )
            for cr in crows
        ]
        conf_by_det: Dict[str, List[TechConflictRecord]] = {}
        for cf in conflicts:
            conf_by_det.setdefault(cf.detection_id, []).append(cf)

        fps = [
            FalsePositiveOverride(
                override_id=fr["override_id"],
                session_id=fr["session_id"],
                detection_id=fr["detection_id"],
                rule_id=fr["rule_id"],
                tech_id=fr["tech_id"],
                override_action=FalsePositiveAction(fr["override_action"]),
                corrected_tech_name=fr["corrected_tech_name"],
                corrected_category=TechCategory(fr["corrected_category"]) if fr["corrected_category"] else None,
                adjusted_confidence=fr["adjusted_confidence"],
                reason=fr["reason"],
                reviewer_note=fr["reviewer_note"],
                created_by=fr["created_by"],
                created_at=fr["created_at"],
            )
            for fr in frows
        ]
        fp_by_det: Dict[str, List[FalsePositiveOverride]] = {}
        for ov in fps:
            if ov.detection_id:
                fp_by_det.setdefault(ov.detection_id, []).append(ov)

        detections: List[TechDetectionRecord] = []
        for dr in drows:
            did = dr["detection_id"]
            evs = ev_by_det.get(did, [])
            assocs = assoc_by_det.get(did, [])
            detections.append(
                TechDetectionRecord(
                    detection_id=did,
                    session_id=dr["session_id"],
                    tech_id=dr["tech_id"],
                    canonical_name=dr["canonical_name"],
                    vendor=dr["vendor"] or "Independent",
                    category=TechCategory(dr["category"]),
                    application=dr["application"],
                    app_id=dr["app_id"],
                    scope_level=TechScopeLevel(dr["scope_level"]),
                    detection_state=TechDetectionState(dr["detection_state"]),
                    confidence=float(dr["confidence"]),
                    confidence_explanation=dr["confidence_explanation"] or "",
                    version_summary=dr["version_summary"],
                    version_candidates=ver_by_det.get(did, []),
                    evidence_records=evs,
                    evidence_sources=sorted({e.evidence_source.value for e in evs}),
                    matching_rules=sorted({e.rule_id for e in evs}),
                    page_associations=sorted({a.page_url for a in assocs if a.page_url}),
                    asset_associations=sorted({a.asset_url for a in assocs if a.asset_url}),
                    endpoint_associations=sorted({a.endpoint_path for a in assocs if a.endpoint_path}),
                    scope_associations=assocs,
                    conflicts=conf_by_det.get(did, []),
                    has_conflict=bool(dr["has_conflict"]),
                    is_false_positive=bool(dr["is_false_positive"]),
                    is_third_party=bool(dr["is_third_party"]),
                    false_positive_overrides=fp_by_det.get(did, []),
                    rule_version=dr["rule_version"],
                    first_seen=dr["first_seen"],
                    last_seen=dr["last_seen"],
                )
            )

        snapshots = [
            TechSnapshot(
                snapshot_id=sr["snapshot_id"],
                session_id=sr["session_id"],
                target=sr["target"],
                canonical_key=sr["canonical_key"],
                rule_catalogue_version=sr["rule_catalogue_version"],
                content_sha256=sr["content_sha256"],
                total_technologies=int(sr["total_technologies"]),
                digest=json.loads(sr["digest_json"] or "{}"),
                created_at=sr["created_at"],
            )
            for sr in snrows
        ]

        cfg = TechIntelConfig.model_validate_json(srow["config_json"]) if srow["config_json"] else TechIntelConfig(profile=srow["profile"])
        return TechIntelSession(
            session_id=srow["session_id"],
            target=srow["target"],
            profile=srow["profile"],
            status=srow["status"],
            cancelled=(srow["status"] == "cancelled"),
            rule_catalogue_version=srow["rule_catalogue_version"],
            config=cfg,
            catalogue_entries=cat_entries,
            detections=detections,
            conflicts=conflicts,
            false_positives=fps,
            snapshots=snapshots,
            graph_metrics=json.loads(srow["metrics_json"] or "{}"),
            created_at=srow["created_at"],
            completed_at=srow["completed_at"],
        )

    def load_snapshot(self, snapshot_id: str):
        self._ensure_tables()
        from reconx.core.tech_intel.models import TechSnapshot

        with self._engine.connect() as conn:
            sr = conn.execute(select(t_snapshots).where(t_snapshots.c.snapshot_id == snapshot_id)).mappings().first()
            if not sr:
                return None
            return TechSnapshot(
                snapshot_id=sr["snapshot_id"],
                session_id=sr["session_id"],
                target=sr["target"],
                canonical_key=sr["canonical_key"],
                rule_catalogue_version=sr["rule_catalogue_version"],
                content_sha256=sr["content_sha256"],
                total_technologies=int(sr["total_technologies"]),
                digest=json.loads(sr["digest_json"] or "{}"),
                created_at=sr["created_at"],
            )
