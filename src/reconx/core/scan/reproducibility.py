"""Horizon Stage 400.7 — Scan Reproducibility Service.

Enables inspecting, explaining, comparing, and reproducing security scans.
Guarantees that reproduction produces a new scan record with fresh authorization
and scope validation, never reusing historical permissions.
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.models import (
    Job,
    Project,
    Scan,
    ScanConfigurationSnapshot,
    ScanTarget,
    Target,
    User,
)
from reconx.core.scan.snapshot import (
    ScanConfigurationSnapshotBuilder,
    compute_deterministic_configuration_fingerprint,
    sanitize_and_redact_secrets,
)
from reconx.core.tools.nuclei_templates import nuclei_template_manager
from reconx.core.tools.registry import tool_registry
from reconx.core.tools.wordlist_manager import wordlist_manager

logger = logging.getLogger("reconx.core.scan.reproducibility")


class ScanReproducibilityService:
    """Manages inspection, comparison, environment readiness, and authorized scan reproduction."""

    @classmethod
    async def get_scan_configuration(
        cls, db: AsyncSession, scan_id: str
    ) -> Dict[str, Any]:
        """Retrieve the effective configuration snapshot for a scan, handling legacy records gracefully."""
        scan = await db.scalar(select(Scan).where(Scan.id == scan_id))
        if not scan:
            raise ValueError(f"Scan with ID '{scan_id}' not found.")

        snapshot = await db.scalar(
            select(ScanConfigurationSnapshot).where(ScanConfigurationSnapshot.scan_id == scan_id)
        )

        if snapshot:
            return {
                "scan_id": scan.id,
                "project_id": scan.project_id,
                "target": snapshot.target,
                "is_legacy": False,
                "schema_version": snapshot.schema_version,
                "fingerprint_sha256": snapshot.fingerprint_sha256,
                "target_scope": json.loads(snapshot.target_scope_json),
                "tools_inventory": json.loads(snapshot.tools_inventory_json),
                "tool_versions": json.loads(snapshot.tool_versions_json),
                "nuclei_metadata": json.loads(snapshot.nuclei_metadata_json),
                "wordlist_metadata": json.loads(snapshot.wordlist_metadata_json),
                "limits_and_concurrency": json.loads(snapshot.limits_and_concurrency_json),
                "validation_reporting": json.loads(snapshot.validation_reporting_json),
                "effective_settings": json.loads(snapshot.effective_settings_json),
                "is_immutable": snapshot.is_immutable,
                "created_by": snapshot.created_by,
                "created_at": snapshot.created_at.isoformat() if hasattr(snapshot.created_at, "isoformat") else str(snapshot.created_at),
            }

        # Graceful legacy fallback for scans executed prior to Stage 400.7
        target = await db.scalar(select(Target).where(Target.id == scan.target_id))
        legacy_effective = {
            "profile": scan.profile,
            "scan_type": scan.scan_type,
            "target": target.target if target else "unknown",
            "legacy_notice": "Scan predates immutable configuration snapshots; metadata reconstructed from scan row.",
        }
        legacy_fp = compute_deterministic_configuration_fingerprint(legacy_effective)
        return {
            "scan_id": scan.id,
            "project_id": scan.project_id,
            "target": target.target if target else "unknown",
            "is_legacy": True,
            "missing_fields": [
                "target_scope_json",
                "tools_inventory_json",
                "tool_versions_json",
                "nuclei_metadata_json",
                "wordlist_metadata_json",
                "limits_and_concurrency_json",
            ],
            "schema_version": "legacy-0.9.0",
            "fingerprint_sha256": legacy_fp,
            "target_scope": {"primary_target": target.target if target else "unknown", "in_scope_patterns": []},
            "tools_inventory": {},
            "tool_versions": {},
            "nuclei_metadata": {},
            "wordlist_metadata": {},
            "limits_and_concurrency": {},
            "validation_reporting": {},
            "effective_settings": legacy_effective,
            "is_immutable": True,
            "created_by": "legacy_system",
            "created_at": scan.created_at.isoformat() if hasattr(scan.created_at, "isoformat") else str(scan.created_at),
        }

    @classmethod
    async def compare_scans(
        cls, db: AsyncSession, scan_id_a: str, scan_id_b: str
    ) -> Dict[str, Any]:
        """Compare configuration snapshots between two scans, identifying exact drift."""
        cfg_a = await cls.get_scan_configuration(db, scan_id_a)
        cfg_b = await cls.get_scan_configuration(db, scan_id_b)

        identical_fingerprint = (cfg_a["fingerprint_sha256"] == cfg_b["fingerprint_sha256"])

        # 1. Tool Version Differences
        tool_vers_a = cfg_a.get("tool_versions", {})
        tool_vers_b = cfg_b.get("tool_versions", {})
        all_tools = sorted(set(tool_vers_a.keys()).union(set(tool_vers_b.keys())))
        tool_version_diffs = {}
        for tool in all_tools:
            va = tool_vers_a.get(tool, "not_used")
            vb = tool_vers_b.get(tool, "not_used")
            if va != vb:
                tool_version_diffs[tool] = {"scan_a": va, "scan_b": vb}

        # 2. Scope & Target Differences
        scope_a = cfg_a.get("target_scope", {})
        scope_b = cfg_b.get("target_scope", {})
        scope_diffs = {
            "target_changed": scope_a.get("primary_target") != scope_b.get("primary_target"),
            "target_a": scope_a.get("primary_target"),
            "target_b": scope_b.get("primary_target"),
            "in_scope_added_in_b": [p for p in scope_b.get("in_scope_patterns", []) if p not in scope_a.get("in_scope_patterns", [])],
            "in_scope_removed_in_b": [p for p in scope_a.get("in_scope_patterns", []) if p not in scope_b.get("in_scope_patterns", [])],
            "out_of_scope_added_in_b": [p for p in scope_b.get("out_of_scope_patterns", []) if p not in scope_a.get("out_of_scope_patterns", [])],
        }

        # 3. Template & Wordlist Differences
        nuc_a = cfg_a.get("nuclei_metadata", {})
        nuc_b = cfg_b.get("nuclei_metadata", {})
        template_diffs = {
            "nuclei_templates_count_a": nuc_a.get("template_count", 0),
            "nuclei_templates_count_b": nuc_b.get("template_count", 0),
            "nuclei_hash_a": nuc_a.get("version_hash", "none"),
            "nuclei_hash_b": nuc_b.get("version_hash", "none"),
            "templates_differ": (nuc_a.get("version_hash") != nuc_b.get("version_hash")),
        }

        wl_a = cfg_a.get("wordlist_metadata", {})
        wl_b = cfg_b.get("wordlist_metadata", {})
        wordlist_diffs = {
            "wordlist_a": wl_a.get("identity", "none"),
            "wordlist_b": wl_b.get("identity", "none"),
            "wordlist_sha256_a": wl_a.get("sha256", "none"),
            "wordlist_sha256_b": wl_b.get("sha256", "none"),
            "wordlists_differ": (wl_a.get("sha256") != wl_b.get("sha256")),
        }

        # 4. Limits Differences
        lim_a = cfg_a.get("limits_and_concurrency", {})
        lim_b = cfg_b.get("limits_and_concurrency", {})
        limit_diffs = {}
        for k in sorted(set(lim_a.keys()).union(set(lim_b.keys()))):
            if lim_a.get(k) != lim_b.get(k):
                limit_diffs[k] = {"scan_a": lim_a.get(k), "scan_b": lim_b.get(k)}

        # 5. Granular Changed Settings
        changed_settings = []
        eff_a = cfg_a.get("effective_settings", {})
        eff_b = cfg_b.get("effective_settings", {})
        for k in sorted(set(eff_a.keys()).union(set(eff_b.keys()))):
            if eff_a.get(k) != eff_b.get(k):
                changed_settings.append({
                    "setting": k,
                    "scan_a_value": eff_a.get(k),
                    "scan_b_value": eff_b.get(k),
                })

        return {
            "scan_id_a": scan_id_a,
            "scan_id_b": scan_id_b,
            "identical_fingerprint": identical_fingerprint,
            "fingerprint_a": cfg_a["fingerprint_sha256"],
            "fingerprint_b": cfg_b["fingerprint_sha256"],
            "changed_settings_count": len(changed_settings),
            "changed_settings": changed_settings,
            "tool_version_differences": tool_version_diffs,
            "scope_differences": scope_diffs,
            "template_differences": template_diffs,
            "wordlist_differences": wordlist_diffs,
            "limit_differences": limit_diffs,
            "is_scan_a_legacy": cfg_a.get("is_legacy", False),
            "is_scan_b_legacy": cfg_b.get("is_legacy", False),
        }

    @classmethod
    async def check_reproduction_readiness(
        cls, db: AsyncSession, scan_id: str
    ) -> Dict[str, Any]:
        """Assess whether a historical scan can be accurately reproduced in current environment."""
        cfg = await cls.get_scan_configuration(db, scan_id)

        readiness_status = "READY"
        limitations: List[str] = []

        if cfg.get("is_legacy", False):
            return {
                "scan_id": scan_id,
                "readiness_status": "LEGACY_METADATA_ONLY",
                "can_reproduce": False,
                "limitations": [
                    "Scan predates Stage 400.7 immutable snapshots.",
                    "Tool versions, template inventories, and limits were not captured.",
                ],
                "tool_readiness": {},
                "template_readiness": {},
                "wordlist_readiness": {},
            }

        # 1. Verify Tools
        tool_readiness: Dict[str, Any] = {}
        tool_versions = cfg.get("tool_versions", {})
        for tool_id, recorded_version in tool_versions.items():
            adapter = tool_registry.get_adapter(tool_id)
            if not adapter:
                readiness_status = "DEPENDENCY_MISSING"
                limitations.append(f"Tool '{tool_id}' is not registered in the system.")
                tool_readiness[tool_id] = {"installed": False, "status": "MISSING"}
                continue

            installed, path, current_version = adapter.refresh_installation_status()
            if not installed:
                if getattr(adapter, "supports_fallback", False) or getattr(adapter, "execution_mode", "") == "fallback":
                    tool_readiness[tool_id] = {"installed": False, "status": "FALLBACK_READY", "mode": "fallback"}
                else:
                    readiness_status = "DEPENDENCY_MISSING"
                    limitations.append(f"Tool '{tool_id}' is not installed (binary not found).")
                    tool_readiness[tool_id] = {"installed": False, "status": "UNAVAILABLE"}
            elif current_version != recorded_version and recorded_version != "unavailable":
                if readiness_status == "READY":
                    readiness_status = "MODIFIED"
                limitations.append(
                    f"Tool '{tool_id}' version mismatch: recorded '{recorded_version}', current '{current_version}'."
                )
                tool_readiness[tool_id] = {
                    "installed": True,
                    "status": "VERSION_MISMATCH",
                    "recorded_version": recorded_version,
                    "current_version": current_version,
                }
            else:
                tool_readiness[tool_id] = {
                    "installed": True,
                    "status": "MATCH",
                    "version": current_version,
                }

        # 2. Verify Nuclei Templates
        nuc_meta = cfg.get("nuclei_metadata", {})
        rec_nuc_hash = nuc_meta.get("version_hash")
        cur_nuc_summary = nuclei_template_manager.get_summary()
        cur_nuc_hash = cur_nuc_summary.get("version_hash")

        template_readiness = {
            "recorded_hash": rec_nuc_hash,
            "current_hash": cur_nuc_hash,
            "match": (rec_nuc_hash == cur_nuc_hash),
        }
        if rec_nuc_hash and cur_nuc_hash and rec_nuc_hash != cur_nuc_hash:
            if readiness_status == "READY":
                readiness_status = "MODIFIED"
            limitations.append(
                f"Nuclei template inventory has changed: snapshot hash '{rec_nuc_hash}', current hash '{cur_nuc_hash}'."
            )

        # 3. Verify Wordlist
        wl_meta = cfg.get("wordlist_metadata", {})
        rec_wl_path = wl_meta.get("path")
        rec_wl_hash = wl_meta.get("sha256")
        wordlist_readiness = {"path": rec_wl_path, "match": True}

        if rec_wl_path and not rec_wl_path.startswith("memory://"):
            import os
            if not os.path.exists(rec_wl_path):
                if readiness_status == "READY":
                    readiness_status = "MODIFIED"
                limitations.append(f"Recorded wordlist file not found at '{rec_wl_path}'; fallback will be used.")
                wordlist_readiness["match"] = False
                wordlist_readiness["status"] = "FILE_MISSING"
            else:
                cur_wl_hash = wordlist_manager.compute_wordlist_hash(rec_wl_path)
                if cur_wl_hash != rec_wl_hash:
                    if readiness_status == "READY":
                        readiness_status = "MODIFIED"
                    limitations.append("Wordlist content has mutated since snapshot.")
                    wordlist_readiness["match"] = False
                    wordlist_readiness["status"] = "HASH_MISMATCH"

        can_reproduce = readiness_status in ("READY", "MODIFIED")

        return {
            "scan_id": scan_id,
            "readiness_status": readiness_status,
            "can_reproduce": can_reproduce,
            "limitations": limitations,
            "tool_readiness": tool_readiness,
            "template_readiness": template_readiness,
            "wordlist_readiness": wordlist_readiness,
            "configuration_fingerprint": cfg.get("fingerprint_sha256"),
        }

    @classmethod
    async def reproduce_scan(
        cls,
        db: AsyncSession,
        scan_id: str,
        project_id: str,
        actor: User,
        parameter_overrides: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Reproduce a historical scan as a NEW scan with strict fresh authorization checks."""
        parameter_overrides = parameter_overrides or {}

        # 1. Fetch historical configuration
        cfg = await cls.get_scan_configuration(db, scan_id)

        target_str = parameter_overrides.get("target") or cfg.get("target")
        if not target_str or target_str == "unknown":
            raise ValueError("Cannot reproduce scan: primary target is invalid or unknown.")

        # 2. Strict Project Ownership & Verification
        project = await db.scalar(select(Project).where(Project.id == project_id))
        if not project:
            raise ValueError(f"Project '{project_id}' not found.")
        if project.owner_id != actor.id and getattr(actor, "role", "") != "admin":
            raise PermissionError("Access denied: You do not have permission to launch scans in this project.")

        # 3. FRESH SCOPE AUTHORIZATION (Never reuse historical permissions)
        # Find or create target in current project
        target_obj = await db.scalar(
            select(Target).where(Target.project_id == project_id, Target.target == target_str)
        )
        if not target_obj:
            from reconx.core.scope import normalize_target
            norm_res = normalize_target(target_str)
            target_obj = Target(
                project_id=project_id,
                target=target_str,
                normalized_value=getattr(norm_res, "value", target_str),
                target_type=norm_res.target_type,
                in_scope=True,
                status="active",
            )
            db.add(target_obj)
            await db.flush()

        # Enforce scope check through canonical authorization gate
        from reconx.api.routes.workspace import authorize_scope
        await authorize_scope(db, project_id, target_obj)

        # 4. Check readiness limitations
        readiness = await cls.check_reproduction_readiness(db, scan_id)
        if readiness["readiness_status"] == "DEPENDENCY_MISSING":
            raise RuntimeError(
                f"Cannot reproduce scan: required tools are missing. Limitations: {'; '.join(readiness['limitations'])}"
            )

        # 5. Create NEW Scan Record (Strictly fresh UUID, never reuse historical ID)
        profile = parameter_overrides.get("profile") or cfg.get("effective_settings", {}).get("profile", "basic")
        scan_type = parameter_overrides.get("scan_type") or cfg.get("effective_settings", {}).get("scan_type", "basic")

        new_scan = Scan(
            id=str(uuid.uuid4()),
            project_id=project_id,
            target_id=target_obj.id,
            scan_type=scan_type,
            profile=profile,
            status="queued",
            created_at=datetime.now(timezone.utc),
        )
        db.add(new_scan)
        await db.flush()

        # Link target in ScanTarget table
        db.add(ScanTarget(scan_id=new_scan.id, target_id=target_obj.id))

        # 6. Build Immutable Configuration Snapshot for New Scan
        effective_opts = dict(cfg.get("limits_and_concurrency", {}))
        effective_opts.update(parameter_overrides)
        new_snapshot = await ScanConfigurationSnapshotBuilder.build_snapshot(
            db=db,
            scan_id=new_scan.id,
            target_str=target_str,
            project_id=project_id,
            scan_type=scan_type,
            profile=profile,
            actor=getattr(actor, "username", "operator"),
            execution_options=effective_opts,
        )

        # 7. Enqueue Jobs for the New Scan
        from reconx.api.routes.workspace import PROFILE_TOOLS
        from reconx.core.jobs.queue import job_queue

        tools_to_run = PROFILE_TOOLS.get(profile, ["subfinder", "httpx", "nuclei"])
        created_jobs = []
        for tool_name in tools_to_run:
            job = Job(scan_id=new_scan.id, tool_id=tool_name, status="QUEUED")
            db.add(job)
            await db.flush()
            created_jobs.append(job.id)
            await job_queue.enqueue(
                tool_id=tool_name,
                target=target_obj.target,
                scan_id=new_scan.id,
                job_id=job.id,
            )

        # 8. Append Audit Trail Event for Scan Reproduction
        from reconx.core.audit.scan_audit_service import scan_audit_service
        await scan_audit_service.record_event(
            db=db,
            scan_id=new_scan.id,
            event_type="SCAN_REPRODUCED",
            actor=getattr(actor, "username", "operator"),
            target_object_id=new_scan.id,
            target_object_type="Scan",
            details={
                "original_scan_id": scan_id,
                "original_fingerprint": cfg.get("fingerprint_sha256"),
                "new_fingerprint": new_snapshot.fingerprint_sha256,
                "readiness_status": readiness["readiness_status"],
                "limitations": readiness["limitations"],
                "fresh_scope_verified": True,
            },
        )

        await db.commit()
        await db.refresh(new_scan)

        logger.info(
            f"Successfully reproduced scan {scan_id} -> new scan {new_scan.id} "
            f"(fingerprint: {new_snapshot.fingerprint_sha256[:16]}...)"
        )

        return {
            "status": "REPRODUCED_SUCCESS",
            "original_scan_id": scan_id,
            "new_scan_id": new_scan.id,
            "project_id": project_id,
            "profile": profile,
            "jobs_enqueued": len(created_jobs),
            "original_fingerprint": cfg.get("fingerprint_sha256"),
            "new_fingerprint": new_snapshot.fingerprint_sha256,
            "readiness_status": readiness["readiness_status"],
            "limitations": readiness["limitations"],
        }
