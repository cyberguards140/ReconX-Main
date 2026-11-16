"""Horizon Stage 400.7 — Scan Configuration Snapshot Manager.

Preserves immutable, versioned snapshots of the effective configuration used at execution time,
including target scope, tool versions, template inventories, wordlist hashes, resource limits,
and deterministic SHA-256 configuration fingerprints with strict zero-secret exposure.
"""

from __future__ import annotations

import copy
import hashlib
import hmac
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.models import (
    Project,
    Scan,
    ScanConfigurationSnapshot,
    ScanTarget,
    Target,
)
from reconx.core.tools.nuclei_templates import nuclei_template_manager
from reconx.core.tools.registry import tool_registry
from reconx.core.tools.wordlist_manager import wordlist_manager

logger = logging.getLogger("reconx.core.scan.snapshot")

SCHEMA_VERSION = "1.0.0"
# Keyed salt for secret fingerprinting to eliminate guessing attacks on low-entropy secrets
SECFP_HMAC_KEY = os.environ.get("RECONX_SECFP_SALT", "reconx-system-hmac-salt-v1").encode("utf-8")
SECRET_KEYWORDS = (
    "secret",
    "password",
    "token",
    "private_key",
    "api_key",
    "auth_token",
    "access_key",
    "credential",
    "jwt",
    "session_secret",
)


def sanitize_and_redact_secrets(data: Any) -> Any:
    """Recursively scrub secrets, replacing with keyed HMAC-SHA256 fingerprints to resist guessing attacks."""
    if isinstance(data, dict):
        sanitized = {}
        for k, v in data.items():
            k_lower = str(k).lower()
            if any(s in k_lower for s in SECRET_KEYWORDS):
                if v is not None:
                    # Keyed HMAC prevents dictionary/guessing attacks on low-entropy secrets
                    digest = hmac.new(SECFP_HMAC_KEY, str(v).encode("utf-8"), hashlib.sha256).hexdigest()[:16]
                    sanitized[k] = f"secfp:{digest}"
                else:
                    sanitized[k] = None
            else:
                sanitized[k] = sanitize_and_redact_secrets(v)
        return sanitized
    elif isinstance(data, list):
        return [sanitize_and_redact_secrets(item) for item in data]
    elif isinstance(data, tuple):
        return [sanitize_and_redact_secrets(item) for item in data]
    elif isinstance(data, (int, float, bool)) or data is None:
        return data
    else:
        return str(data)


def compute_deterministic_configuration_fingerprint(config_dict: Dict[str, Any]) -> str:
    """Compute deterministic SHA-256 digest over canonical JSON representation."""
    sanitized = sanitize_and_redact_secrets(config_dict)
    canonical_json = json.dumps(sanitized, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical_json).hexdigest()


class ScanConfigurationSnapshotBuilder:
    """Constructs, validates, and persists immutable scan configuration snapshots."""

    @classmethod
    async def build_snapshot(
        cls,
        db: AsyncSession,
        scan_id: str,
        target_str: str,
        project_id: str,
        scan_type: str = "basic",
        profile: str = "basic",
        actor: str = "operator",
        execution_options: Optional[Dict[str, Any]] = None,
    ) -> ScanConfigurationSnapshot:
        """Assembles effective configuration snapshot for a scan at execution time."""
        execution_options = execution_options or {}

        # 1. Target and Authorized Scope
        # Retrieve all project scope rules
        scope_rules = list(
            (
                await db.scalars(
                    select(Target).where(Target.project_id == project_id, Target.is_scope_rule.is_(True))
                )
            ).all()
        )
        in_scope_patterns = [r.pattern or r.target for r in scope_rules if r.in_scope]
        out_of_scope_patterns = [r.pattern or r.target for r in scope_rules if not r.in_scope]

        target_scope = {
            "primary_target": target_str,
            "in_scope_patterns": sorted(in_scope_patterns),
            "out_of_scope_patterns": sorted(out_of_scope_patterns),
            "excluded_hosts": sorted(execution_options.get("excluded_hosts", [])),
            "excluded_paths": sorted(execution_options.get("excluded_paths", ["/logout", "/signout", "/delete"])),
            "excluded_asset_types": sorted(execution_options.get("excluded_asset_types", [])),
        }

        # 2. Selected Tools & Version Inventory
        # Resolve tools for profile
        from reconx.api.routes.workspace import PROFILE_TOOLS
        tools_to_run = sorted(PROFILE_TOOLS.get(profile, ["subfinder", "dnsx", "httpx", "nuclei"]))
        tool_versions: Dict[str, str] = {}
        tools_inventory: Dict[str, Any] = {}

        for tool_id in tools_to_run:
            adapter = tool_registry.get_adapter(tool_id)
            if adapter:
                installed, path, version = adapter.refresh_installation_status()
                tool_versions[tool_id] = version or "unavailable"
                tools_inventory[tool_id] = {
                    "installed": installed,
                    "version": version or "unavailable",
                    "execution_mode": "native" if installed else "fallback",
                    "default_timeout": adapter.default_timeout,
                    "risk_level": adapter.metadata.risk_level,
                }
            else:
                tool_versions[tool_id] = "unknown"
                tools_inventory[tool_id] = {"installed": False, "version": "unknown"}

        # 3. Nuclei Template Inventory Metadata
        nuclei_summary = nuclei_template_manager.get_summary()
        nuclei_metadata = {
            "template_count": nuclei_summary.get("template_count", 0),
            "valid_templates": nuclei_summary.get("valid_templates", 0),
            "version_hash": nuclei_summary.get("version_hash", "none"),
            "offline_flags": ["-duc", "-ni"],
            "root_paths": nuclei_summary.get("root_paths", []),
        }

        # 4. Wordlist Identity & Hash
        wordlist_candidates = [
            "/usr/share/wordlists/dirb/common.txt",
            "/usr/share/wordlists/dirbuster/directory-list-2.3-small.txt",
            "/usr/share/seclists/Discovery/Web-Content/common.txt",
        ]
        chosen_wordlist = execution_options.get("wordlist_path")
        if not chosen_wordlist:
            import os
            for cand in wordlist_candidates:
                if os.path.exists(cand):
                    chosen_wordlist = cand
                    break
        chosen_wordlist = chosen_wordlist or "built-in:default_common_wordlist"

        if chosen_wordlist.startswith("built-in"):
            from reconx.core.tools.wordlist_manager import DEFAULT_COMMON_WORDLIST
            wl_hash = hashlib.sha256(DEFAULT_COMMON_WORDLIST.encode("utf-8")).hexdigest()
            wl_meta = {
                "identity": "built-in:default_common",
                "path": "memory://default_common.txt",
                "sha256": wl_hash,
                "lines": len(DEFAULT_COMMON_WORDLIST.strip().splitlines()),
                "is_fallback": True,
            }
        else:
            wl_hash = wordlist_manager.compute_wordlist_hash(chosen_wordlist)
            vmeta = wordlist_manager.validate_wordlist(chosen_wordlist)
            wl_meta = {
                "identity": chosen_wordlist,
                "path": chosen_wordlist,
                "sha256": wl_hash,
                "lines": vmeta.line_count,
                "is_fallback": False,
            }

        # 5. Resource Limits, Concurrency & Timeouts
        limits = {
            "timeout_seconds": execution_options.get("timeout_seconds", 300),
            "rate_limit_rps": execution_options.get("rate_limit_rps", 150),
            "concurrency_limit": execution_options.get("concurrency_limit", 4),
            "max_memory_output_cap_bytes": 10485760,  # 10 MB
            "offline_requests_budget": 0,
        }

        # 6. Validation & Reporting Settings
        validation_reporting = {
            "auto_validation_enabled": execution_options.get("auto_validation", True),
            "anti_xss_autoescape": True,
            "report_formats": ["html", "json"],
            "coverage_remediation_threshold": 0.80,
        }

        # 7. Assembled Canonical Effective Configuration
        effective_settings = {
            "schema_version": SCHEMA_VERSION,
            "scan_type": scan_type,
            "profile": profile,
            "target_scope": target_scope,
            "tools": tools_inventory,
            "tool_versions": tool_versions,
            "nuclei": nuclei_metadata,
            "wordlist": wl_meta,
            "limits": limits,
            "validation_reporting": validation_reporting,
            "execution_options": execution_options,
        }

        # Sanitize any raw secrets in settings
        sanitized_effective = sanitize_and_redact_secrets(effective_settings)

        # 8. Deterministic SHA-256 Configuration Fingerprint
        fingerprint = compute_deterministic_configuration_fingerprint(sanitized_effective)

        # 9. Create Snapshot Record
        snapshot = ScanConfigurationSnapshot(
            id=str(uuid.uuid4()),
            scan_id=scan_id,
            schema_version=SCHEMA_VERSION,
            fingerprint_sha256=fingerprint,
            target=target_str,
            target_scope_json=json.dumps(target_scope, sort_keys=True),
            tools_inventory_json=json.dumps(tools_inventory, sort_keys=True),
            tool_versions_json=json.dumps(tool_versions, sort_keys=True),
            nuclei_metadata_json=json.dumps(nuclei_metadata, sort_keys=True),
            wordlist_metadata_json=json.dumps(wl_meta, sort_keys=True),
            limits_and_concurrency_json=json.dumps(limits, sort_keys=True),
            validation_reporting_json=json.dumps(validation_reporting, sort_keys=True),
            effective_settings_json=json.dumps(sanitized_effective, sort_keys=True),
            is_immutable=True,
            created_by=actor,
        )

        db.add(snapshot)
        await db.flush()
        logger.info(
            f"Created immutable configuration snapshot {snapshot.id} for scan {scan_id} "
            f"with fingerprint {fingerprint[:16]}..."
        )
        return snapshot
