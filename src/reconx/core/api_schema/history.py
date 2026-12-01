"""
ReconX Stage 35 — Content-Addressed Schema Snapshot Store & Structural Diff Engine.

Preserves immutable SHA-256 snapshots of redacted normalized specifications and computes
semantic diffs with breaking vs non-breaking impact heuristics.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Dict, List, Optional, Tuple

from reconx.core.api_schema.models import (
    NormalizedOperation,
    NormalizedSpecDocument,
    SchemaChangeCategory,
    SchemaChangeImpact,
    SchemaChangeRecord,
    SchemaChangeType,
    SchemaDiffReport,
    SchemaSnapshot,
)


class SchemaHistoryTracker:
    """Maintains immutable spec snapshots and performs structured schema diffing."""

    @staticmethod
    def compute_spec_key(spec: NormalizedSpecDocument) -> str:
        ident = spec.canonical_url or spec.title or spec.source_location or spec.spec_id
        seed = f"{spec.target.lower().strip()}::{ident.strip()}"
        return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:24]

    @staticmethod
    def build_digest(spec: NormalizedSpecDocument) -> Dict[str, object]:
        ops_map: Dict[str, dict] = {}
        for op in spec.operations:
            key = f"{op.http_method.upper()} {op.normalized_path}"
            ops_map[key] = {
                "operation_id": op.operation_id,
                "deprecated": op.deprecated,
                "parameters": {
                    f"{p.location}:{p.name}": {
                        "required": p.required,
                        "type": p.schema_type,
                        "format": p.schema_format,
                        "deprecated": p.deprecated,
                    }
                    for p in op.parameters
                },
                "request_bodies": {
                    rb.content_type: {
                        "required": rb.required,
                        "schema_type": rb.schema_type,
                        "required_fields": sorted(rb.required_fields),
                        "property_names": sorted(rb.property_names),
                    }
                    for rb in op.request_bodies
                },
                "responses": {
                    f"{r.status_code}:{r.content_type or '*'}": {
                        "description": r.description,
                        "schema_ref": r.schema_ref,
                    }
                    for r in op.responses
                },
                "security": sorted(
                    f"{s.scheme_name}:{','.join(sorted(s.scopes))}" for s in op.security_requirements
                ),
            }

        comps_map = {
            f"{c.component_kind}:{c.name}": {
                "type": c.schema_type,
                "required": sorted(c.required_fields),
                "properties": sorted(c.properties.keys()),
                "composition": c.composition_kind,
            }
            for c in spec.components
        }
        sec_map = {
            s.scheme_name: {
                "type": s.scheme_type,
                "http_scheme": s.http_scheme,
                "api_key_in": s.api_key_in,
                "scopes": sorted(s.scopes),
            }
            for s in spec.security_schemes
        }
        return {
            "declared_version": spec.declared_version,
            "api_version": spec.api_version,
            "servers": sorted(s.resolved_base_url or s.url for s in spec.servers),
            "operations": ops_map,
            "components": comps_map,
            "security_schemes": sec_map,
        }

    def create_snapshot(self, spec: NormalizedSpecDocument) -> SchemaSnapshot:
        digest = self.build_digest(spec)
        canonical_key = self.compute_spec_key(spec)
        return SchemaSnapshot(
            spec_id=spec.spec_id,
            content_sha256=spec.content_sha256,
            canonical_key=canonical_key,
            declared_version=spec.declared_version,
            operation_count=len(spec.operations),
            raw_redacted_text=spec.raw_redacted_text,
            normalized_digest=digest,
            created_at=datetime.now(timezone.utc),
        )

    def compare_snapshots(self, baseline: SchemaSnapshot, current: SchemaSnapshot) -> SchemaDiffReport:
        changes: List[SchemaChangeRecord] = []
        d1 = baseline.normalized_digest or {}
        d2 = current.normalized_digest or {}

        def add_change(
            cat: SchemaChangeCategory,
            ctype: SchemaChangeType,
            impact: SchemaChangeImpact,
            subject: str,
            before: Optional[str],
            after: Optional[str],
        ) -> None:
            changes.append(
                SchemaChangeRecord(
                    baseline_snapshot_id=baseline.snapshot_id,
                    current_snapshot_id=current.snapshot_id,
                    spec_key=current.canonical_key,
                    category=cat,
                    change_type=ctype,
                    impact=impact,
                    subject_path=subject,
                    before_summary=before,
                    after_summary=after,
                )
            )

        # 1. Version & Servers
        if d1.get("api_version") != d2.get("api_version") or d1.get("declared_version") != d2.get("declared_version"):
            add_change(
                SchemaChangeCategory.VERSION,
                SchemaChangeType.MODIFIED,
                SchemaChangeImpact.NON_BREAKING_CANDIDATE,
                "info.version",
                f"{d1.get('declared_version')} / {d1.get('api_version')}",
                f"{d2.get('declared_version')} / {d2.get('api_version')}",
            )

        s1 = set(d1.get("servers") or [])
        s2 = set(d2.get("servers") or [])
        for removed in sorted(s1 - s2):
            add_change(
                SchemaChangeCategory.SERVER,
                SchemaChangeType.REMOVED,
                SchemaChangeImpact.BREAKING_CANDIDATE,
                f"servers:{removed}",
                removed,
                None,
            )
        for added in sorted(s2 - s1):
            add_change(
                SchemaChangeCategory.SERVER,
                SchemaChangeType.ADDED,
                SchemaChangeImpact.NON_BREAKING_CANDIDATE,
                f"servers:{added}",
                None,
                added,
            )

        # 2. Security Schemes
        sec1 = d1.get("security_schemes") or {}
        sec2 = d2.get("security_schemes") or {}
        for k in sorted(set(sec1) - set(sec2)):
            add_change(SchemaChangeCategory.SECURITY, SchemaChangeType.REMOVED, SchemaChangeImpact.BREAKING_CANDIDATE, f"securitySchemes.{k}", json.dumps(sec1[k]), None)
        for k in sorted(set(sec2) - set(sec1)):
            add_change(SchemaChangeCategory.SECURITY, SchemaChangeType.ADDED, SchemaChangeImpact.NON_BREAKING_CANDIDATE, f"securitySchemes.{k}", None, json.dumps(sec2[k]))
        for k in sorted(set(sec1) & set(sec2)):
            if sec1[k] != sec2[k]:
                add_change(SchemaChangeCategory.SECURITY, SchemaChangeType.MODIFIED, SchemaChangeImpact.UNKNOWN_IMPACT, f"securitySchemes.{k}", json.dumps(sec1[k]), json.dumps(sec2[k]))

        # 3. Operations
        ops1 = d1.get("operations") or {}
        ops2 = d2.get("operations") or {}
        for op_key in sorted(set(ops1) - set(ops2)):
            add_change(SchemaChangeCategory.OPERATION, SchemaChangeType.REMOVED, SchemaChangeImpact.BREAKING_CANDIDATE, op_key, "present", "removed")
        for op_key in sorted(set(ops2) - set(ops1)):
            add_change(SchemaChangeCategory.OPERATION, SchemaChangeType.ADDED, SchemaChangeImpact.NON_BREAKING_CANDIDATE, op_key, "absent", "added")

        for op_key in sorted(set(ops1) & set(ops2)):
            o1, o2 = ops1[op_key], ops2[op_key]
            if not o1.get("deprecated") and o2.get("deprecated"):
                add_change(SchemaChangeCategory.OPERATION, SchemaChangeType.DEPRECATED, SchemaChangeImpact.NON_BREAKING_CANDIDATE, op_key, "deprecated=false", "deprecated=true")

            # Parameters
            p1 = o1.get("parameters") or {}
            p2 = o2.get("parameters") or {}
            for pk in sorted(set(p1) - set(p2)):
                add_change(SchemaChangeCategory.PARAMETER, SchemaChangeType.REMOVED, SchemaChangeImpact.BREAKING_CANDIDATE, f"{op_key} param {pk}", json.dumps(p1[pk]), None)
            for pk in sorted(set(p2) - set(p1)):
                imp = SchemaChangeImpact.BREAKING_CANDIDATE if p2[pk].get("required") else SchemaChangeImpact.NON_BREAKING_CANDIDATE
                add_change(SchemaChangeCategory.PARAMETER, SchemaChangeType.ADDED, imp, f"{op_key} param {pk}", None, json.dumps(p2[pk]))
            for pk in sorted(set(p1) & set(p2)):
                if p1[pk] != p2[pk]:
                    became_req = (not p1[pk].get("required")) and bool(p2[pk].get("required"))
                    type_changed = p1[pk].get("type") != p2[pk].get("type")
                    imp = SchemaChangeImpact.BREAKING_CANDIDATE if (became_req or type_changed) else SchemaChangeImpact.NON_BREAKING_CANDIDATE
                    add_change(SchemaChangeCategory.PARAMETER, SchemaChangeType.MODIFIED, imp, f"{op_key} param {pk}", json.dumps(p1[pk]), json.dumps(p2[pk]))

            # Request bodies
            rb1 = o1.get("request_bodies") or {}
            rb2 = o2.get("request_bodies") or {}
            for ct in sorted(set(rb1) - set(rb2)):
                add_change(SchemaChangeCategory.REQUEST_BODY, SchemaChangeType.REMOVED, SchemaChangeImpact.BREAKING_CANDIDATE, f"{op_key} body {ct}", json.dumps(rb1[ct]), None)
            for ct in sorted(set(rb2) - set(rb1)):
                imp = SchemaChangeImpact.BREAKING_CANDIDATE if rb2[ct].get("required") else SchemaChangeImpact.NON_BREAKING_CANDIDATE
                add_change(SchemaChangeCategory.REQUEST_BODY, SchemaChangeType.ADDED, imp, f"{op_key} body {ct}", None, json.dumps(rb2[ct]))
            for ct in sorted(set(rb1) & set(rb2)):
                if rb1[ct] != rb2[ct]:
                    new_req = set(rb2[ct].get("required_fields") or []) - set(rb1[ct].get("required_fields") or [])
                    imp = SchemaChangeImpact.BREAKING_CANDIDATE if (new_req or ((not rb1[ct].get("required")) and rb2[ct].get("required"))) else SchemaChangeImpact.NON_BREAKING_CANDIDATE
                    add_change(SchemaChangeCategory.REQUEST_BODY, SchemaChangeType.MODIFIED, imp, f"{op_key} body {ct}", json.dumps(rb1[ct]), json.dumps(rb2[ct]))

            # Responses
            r1 = o1.get("responses") or {}
            r2 = o2.get("responses") or {}
            for rk in sorted(set(r1) - set(r2)):
                add_change(SchemaChangeCategory.RESPONSE, SchemaChangeType.REMOVED, SchemaChangeImpact.BREAKING_CANDIDATE, f"{op_key} resp {rk}", json.dumps(r1[rk]), None)
            for rk in sorted(set(r2) - set(r1)):
                add_change(SchemaChangeCategory.RESPONSE, SchemaChangeType.ADDED, SchemaChangeImpact.NON_BREAKING_CANDIDATE, f"{op_key} resp {rk}", None, json.dumps(r2[rk]))

            # Operation Security
            sec_op1 = o1.get("security") or []
            sec_op2 = o2.get("security") or []
            if sec_op1 != sec_op2:
                imp = SchemaChangeImpact.BREAKING_CANDIDATE if (not sec_op1 and sec_op2) else SchemaChangeImpact.UNKNOWN_IMPACT
                add_change(SchemaChangeCategory.SECURITY, SchemaChangeType.MODIFIED, imp, f"{op_key} security", json.dumps(sec_op1), json.dumps(sec_op2))

        # 4. Components
        c1 = d1.get("components") or {}
        c2 = d2.get("components") or {}
        for ck in sorted(set(c1) - set(c2)):
            add_change(SchemaChangeCategory.COMPONENT, SchemaChangeType.REMOVED, SchemaChangeImpact.BREAKING_CANDIDATE, ck, json.dumps(c1[ck]), None)
        for ck in sorted(set(c2) - set(c1)):
            add_change(SchemaChangeCategory.COMPONENT, SchemaChangeType.ADDED, SchemaChangeImpact.NON_BREAKING_CANDIDATE, ck, None, json.dumps(c2[ck]))
        for ck in sorted(set(c1) & set(c2)):
            if c1[ck] != c2[ck]:
                new_req = set(c2[ck].get("required") or []) - set(c1[ck].get("required") or [])
                imp = SchemaChangeImpact.BREAKING_CANDIDATE if (new_req or c1[ck].get("type") != c2[ck].get("type")) else SchemaChangeImpact.NON_BREAKING_CANDIDATE
                add_change(SchemaChangeCategory.COMPONENT, SchemaChangeType.MODIFIED, imp, ck, json.dumps(c1[ck]), json.dumps(c2[ck]))

        return SchemaDiffReport(
            baseline_snapshot_id=baseline.snapshot_id,
            current_snapshot_id=current.snapshot_id,
            spec_key=current.canonical_key,
            total_changes=len(changes),
            added_count=sum(1 for c in changes if c.change_type == SchemaChangeType.ADDED),
            removed_count=sum(1 for c in changes if c.change_type == SchemaChangeType.REMOVED),
            modified_count=sum(1 for c in changes if c.change_type == SchemaChangeType.MODIFIED),
            deprecated_count=sum(1 for c in changes if c.change_type == SchemaChangeType.DEPRECATED),
            breaking_candidate_count=sum(1 for c in changes if c.impact == SchemaChangeImpact.BREAKING_CANDIDATE),
            non_breaking_candidate_count=sum(1 for c in changes if c.impact == SchemaChangeImpact.NON_BREAKING_CANDIDATE),
            changes=changes,
        )
