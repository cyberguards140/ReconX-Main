"""
ReconX Stage 42 — Update Availability, Release Intelligence & Manual Remediation Guidance.

Never auto-installs or auto-upgrades binaries; keeps update status distinct from Stage 41 EOL lifecycle
status and keeps tool security advisories distinct from target vulnerability findings.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Callable, Dict, List, Optional, Tuple

from reconx.core.external_intel.service import external_intel_service
from reconx.core.tech_lifecycle.catalogue import VendorProductCatalogue
from reconx.core.tech_lifecycle.evaluator import LifecycleRuleEngine
from reconx.core.tech_lifecycle.models import TechLifecycleConfig, VersionObservationRecord
from reconx.core.tech_lifecycle.providers import (
    fetch_external_lifecycle_data,
    register_stage41_lifecycle_providers,
)
from reconx.core.tech_lifecycle.version_engine import LifecycleVersionEngine
from reconx.core.tool_health.models import (
    ToolCatalogEntry,
    ToolHealthConfig,
    UpdateAdvisoryRecord,
    UpdateAvailabilityState,
)
from reconx.core.tool_health.security import capture_redacted_excerpt, validate_outbound_provider_url

_ALLOWED_RELEASE_HOSTS = {
    "github_releases": "api.github.com",
    "pypi_json": "pypi.org",
    "nodejs_dist": "nodejs.org",
    "python_devguide": "peps.python.org",
    "endoflife_date": "endoflife.date",
    "npm_registry": "registry.npmjs.org",
}


def _ver_cmp(a: str, b: str) -> int:
    da = LifecycleVersionEngine.parse_version(a)
    db = LifecycleVersionEngine.parse_version(b)
    if da.major is None or db.major is None:
        return 0
    ta = (da.major, da.minor or 0, da.patch or 0)
    tb = (db.major, db.minor or 0, db.patch or 0)
    if ta < tb:
        return -1
    if ta > tb:
        return 1
    return 0


class UpdateAndAdvisoryIntelligence:
    """Checks official release metadata & Stage 41 lifecycle context safely (guidance only)."""

    def __init__(self, lifecycle_catalogue: Optional[VendorProductCatalogue] = None) -> None:
        self.lc_catalogue = lifecycle_catalogue or VendorProductCatalogue()
        self.lc_rule_engine = LifecycleRuleEngine(self.lc_catalogue)

    def resolve_lifecycle_status(
        self,
        entry: ToolCatalogEntry,
        installed_version: Optional[str],
    ) -> Tuple[str, Optional[str]]:
        if not entry.lifecycle_product_id or not installed_version:
            return "unknown", None
        detail = LifecycleVersionEngine.parse_version(installed_version, source_confidence_kind="explicit_disclosed")
        obs = VersionObservationRecord(
            session_id="th_lc_bridge",
            application="local_host",
            raw_tech_name=entry.lifecycle_product_id,
            product_id=entry.lifecycle_product_id,
            canonical_name=entry.display_name,
            detail=detail,
            tech_confidence=1.0,
            source_stage="stage42",
        )
        evs, _, _ = self.lc_rule_engine.evaluate_all(
            session_id="th_lc_bridge",
            observations=[obs],
            config=TechLifecycleConfig(enable_graph_integration=False),
        )
        if not evs:
            return "unknown", None
        return evs[0].lifecycle_status.value, evs[0].latest_supported_release

    @classmethod
    def fetch_release_metadata(
        cls,
        entry: ToolCatalogEntry,
        *,
        http_fetcher: Optional[Callable[[str, Any, float, int], Tuple[int, Dict[str, str], str]]] = None,
        timeout_seconds: float = 5.0,
    ) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str], Optional[str]]:
        """
        Return (latest_version, release_date, release_url, advisory_summary, error_msg) from official feeds.
        Never executes downloaded content or builds CLI arguments from untrusted response bodies.
        """
        src = entry.release_source_type
        ident = entry.release_identifier
        if not src or not ident:
            return None, None, entry.source_repo, None, "No official release feed mapped"

        host = _ALLOWED_RELEASE_HOSTS.get(src)
        if not host:
            return None, None, entry.source_repo, None, f"Unsupported release feed '{src}'"

        url = (
            f"https://api.github.com/repos/{ident}/releases"
            if src == "github_releases"
            else f"https://pypi.org/pypi/{ident}/json"
            if src == "pypi_json"
            else f"https://{host}/"
        )
        validate_outbound_provider_url(url, [host])

        try:
            reg = external_intel_service.registry
            register_stage41_lifecycle_providers(reg)
            policies, releases, err = asyncio.run(
                fetch_external_lifecycle_data(
                    provider_id=src,
                    product_id=entry.lifecycle_product_id or entry.tool_id,
                    identifier=ident,
                    registry=reg,
                    vault=external_intel_service.vault,
                    quota_mgr=external_intel_service.quota_mgr,
                    http_fetcher=http_fetcher,
                    timeout_sec=timeout_seconds,
                )
            )
            if err:
                return None, None, entry.source_repo, None, err
            if releases:
                non_pre = [
                    r for r in releases
                    if str(getattr(r.channel, "value", r.channel)).lower() != "preview"
                ]
                pool = non_pre or releases
                best_rel = pool[0]
                for cand in pool[1:]:
                    if _ver_cmp(cand.version_str, best_rel.version_str) > 0:
                        best_rel = cand
                return (
                    best_rel.version_str,
                    best_rel.release_date,
                    best_rel.source_url or entry.source_repo,
                    None,
                    None,
                )
            if policies:
                best = sorted(policies, key=lambda p: p.branch_cycle)[-1]
                return best.latest_branch_release or best.branch_cycle, best.eol_effective_date, entry.source_repo, None, None
            return None, None, entry.source_repo, None, "Empty release response"
        except Exception as exc:
            return None, None, entry.source_repo, None, capture_redacted_excerpt(str(exc), max_bytes=512)[0]

    def evaluate_update(
        self,
        entry: ToolCatalogEntry,
        installed_version: Optional[str],
        *,
        session_id: str = "",
        config: ToolHealthConfig,
        http_fetcher: Optional[Callable[[str, Any, float, int], Tuple[int, Dict[str, str], str]]] = None,
    ) -> UpdateAdvisoryRecord:
        lc_status, lc_supported = (
            self.resolve_lifecycle_status(entry, installed_version)
            if config.enable_lifecycle_context
            else ("unknown", None)
        )

        # Consent gate: only query remote official release feeds when explicitly enabled & confirmed (or mocked fetcher provided)
        latest_ver: Optional[str] = None
        rel_date: Optional[str] = None
        rel_url: Optional[str] = entry.source_repo or entry.documentation_url
        adv_note: Optional[str] = None
        fetch_err: Optional[str] = None

        allow_remote = config.enable_update_intelligence and config.confirm_external_release_lookup
        if allow_remote and entry.release_source_type:
            latest_ver, rel_date, fetched_url, adv_note, fetch_err = self.fetch_release_metadata(
                entry,
                http_fetcher=http_fetcher,
                timeout_seconds=config.check_timeout_seconds,
            )
            if fetched_url:
                rel_url = fetched_url

        if not installed_version:
            state = UpdateAvailabilityState.VERSION_UNKNOWN
        elif fetch_err and allow_remote:
            state = UpdateAvailabilityState.UPDATE_CHECK_FAILED
        elif not latest_ver:
            state = UpdateAvailabilityState.LATEST_UNAVAILABLE
        else:
            cmp_res = _ver_cmp(installed_version, latest_ver)
            if cmp_res >= 0:
                state = UpdateAvailabilityState.UP_TO_DATE
            else:
                da = LifecycleVersionEngine.parse_version(installed_version)
                db = LifecycleVersionEngine.parse_version(latest_ver)
                if da.major is not None and db.major is not None and db.major > da.major:
                    state = UpdateAvailabilityState.MAJOR_UPDATE_AVAILABLE
                else:
                    state = UpdateAvailabilityState.UPDATE_AVAILABLE

        manual_guide = (
            f"Manual update guidance ({entry.install_method}): {entry.install_guidance}. Review release notes at {rel_url} and back up existing config before upgrading."
            if entry.install_guidance
            else (f"Consult official documentation at {rel_url}." if rel_url else None)
        )

        breaking = None
        if state == UpdateAvailabilityState.MAJOR_UPDATE_AVAILABLE and entry.changed_args:
            breaking = "Check major release notes for flag/schema shifts: " + "; ".join(
                f"{k}: {v}" for k, v in entry.changed_args.items()
            )

        return UpdateAdvisoryRecord(
            session_id=session_id,
            tool_id=entry.tool_id,
            installed_version=installed_version,
            latest_known_version=latest_ver,
            latest_stable_version=latest_ver,
            latest_supported_version=lc_supported,
            release_channel=config.release_channel_filter,
            update_state=state,
            lifecycle_status=lc_status,
            source_name=entry.release_source_type if allow_remote else "offline_local_metadata",
            release_url=rel_url,
            release_date=rel_date,
            advisory_summary=adv_note or fetch_err,
            breaking_changes=breaking,
            manual_guidance=manual_guide,
            target_vuln_assessed=False,
        )
