"""
ReconX Stage 45 — Disappearance, Absence & Reappearance Assessment Engine.

Strict Core Rule:
- Not observed != deleted.
- Partial/failed scans, disabled stages/capabilities, rate-limited or unavailable
  sources MUST NEVER classify missing items as absent; they mark
  `collection_incomplete` or `source_unavailable`.
- Reappearing entities link back to the existing Stage 43 canonical identity while
  preserving the prior absence/not-observed record intact.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.evolution.models import (
    ChangeFamily,
    ChangeType,
    EvolutionConfig,
    PresenceState,
    SnapshotCompleteness,
    SnapshotEntityEntry,
    SnapshotRecord,
)

# Entity types produced primarily by specific source tools/stages
_SOURCE_DEPENDENCY_HINT: Dict[str, set[str]] = {
    "dnsx": {"dns_record", "hostname", "mx_record", "nameserver", "txt_record", "caa_record"},
    "subfinder": {"subdomain", "hostname"},
    "nmap": {"port", "network_service"},
    "naabu": {"port", "network_service"},
    "httpx": {"web_origin", "web_page", "url", "technology"},
    "katana": {"url", "web_page", "http_resource", "static_asset"},
    "js_discovery": {"js_asset", "script_bundle", "source_map"},
    "js_endpoints": {"api_endpoint", "frontend_call_site"},
    "api_schema": {"api_schema", "api_operation"},
    "external_intel": {"provider_observation", "external_source_record"},
}


class PresenceAndAbsenceEvaluator:
    """Evaluates entity presence transitions cleanly without false removal claims."""

    @staticmethod
    def classify_missing_entity(
        *,
        entity: SnapshotEntityEntry,
        baseline: SnapshotRecord,
        current: SnapshotRecord,
        cfg: EvolutionConfig,
        prior_consecutive_misses: int = 0,
    ) -> Tuple[PresenceState, ChangeType, str]:
        et = entity.entity_type.lower()
        curr_complete = current.completeness_state == SnapshotCompleteness.COMPLETE

        # 1. Did any source tool responsible for this entity fail / remain unavailable?
        unavail_l = {s.lower() for s in current.unavailable_tools + current.rate_limited_providers + current.timed_out_sources}
        entity_sources = {s.lower() for s in entity.source_tools}
        if cfg.distinguish_source_failure_from_absence:
            if entity_sources & unavail_l:
                return (
                    PresenceState.SOURCE_UNAVAILABLE,
                    ChangeType.SOURCE_UNAVAILABLE_UNCERTAIN,
                    f"Source(s) {sorted(entity_sources & unavail_l)} were unavailable/rate-limited in '{current.snapshot_id}'; asset is NOT marked absent or deleted.",
                )
            for tool_name, etypes in _SOURCE_DEPENDENCY_HINT.items():
                if tool_name in unavail_l and et in etypes:
                    return (
                        PresenceState.SOURCE_UNAVAILABLE,
                        ChangeType.SOURCE_UNAVAILABLE_UNCERTAIN,
                        f"Expected discovery tool '{tool_name}' was unavailable in current snapshot; disappearance is ambiguous.",
                    )

        # 2. Was required discovery capability or stage disabled, or was the snapshot partial/failed?
        if not curr_complete:
            return (
                PresenceState.COLLECTION_INCOMPLETE,
                ChangeType.COLLECTION_INCOMPLETE_UNCERTAIN,
                f"Current snapshot '{current.snapshot_id}' is '{current.completeness_state.value}' (incomplete collection); missing observation is NOT treated as deleted.",
            )

        if baseline.enabled_capabilities and current.enabled_capabilities:
            base_caps = set(baseline.enabled_capabilities)
            curr_caps = set(current.enabled_capabilities)
            if base_caps - curr_caps:
                # If a capability relevant to this entity was turned off in current snapshot
                for tool_name, etypes in _SOURCE_DEPENDENCY_HINT.items():
                    if tool_name in (base_caps - curr_caps) and et in etypes:
                        return (
                            PresenceState.COLLECTION_INCOMPLETE,
                            ChangeType.COLLECTION_INCOMPLETE_UNCERTAIN,
                            f"Capability '{tool_name}' was disabled in '{current.snapshot_id}'; entity cannot be assumed removed.",
                        )

        # 3. Complete compatible snapshot -> default wording is ALWAYS no_longer_observed (never deleted)
        misses_now = prior_consecutive_misses + 1
        ct_default = ChangeType.PORT_NO_LONGER_OBSERVED if et in ("port", "network_service") else (
            ChangeType.URL_NO_LONGER_OBSERVED if et in ("url", "web_page") else (
                ChangeType.TECH_NO_LONGER_DETECTED if et == "technology" else ChangeType.NO_LONGER_OBSERVED
            )
        )

        if cfg.absence_policy == "not_observed_default" or not cfg.require_complete_for_absence:
            return (
                PresenceState.NOT_OBSERVED_LATEST,
                ct_default,
                f"Not observed in complete snapshot '{current.snapshot_id}' (interval check). Note: Not observed != confirmed deleted.",
            )

        if misses_now >= cfg.min_complete_misses_for_confirmed_absent and not cfg.forbid_missing_equals_deleted:
            # Guard ensures confirmed_absent only states insufficient repeated observation, still never physical delete
            return (
                PresenceState.CONFIRMED_ABSENT,
                ChangeType.CONFIRMED_ABSENT_ASSET,
                f"Absent across {misses_now} consecutive complete collections under policy '{cfg.absence_policy}'.",
            )
        if cfg.absence_policy in ("conservative_multi_run", "strict_complete_only"):
            if misses_now >= cfg.min_complete_misses_for_confirmed_absent:
                return (
                    PresenceState.CONFIRMED_ABSENT,
                    ChangeType.CONFIRMED_ABSENT_ASSET,
                    f"Not observed across {misses_now} consecutive complete collections under explicit policy '{cfg.absence_policy}' (historical evidence preserved).",
                )
            if misses_now >= cfg.min_complete_misses_for_potential_absent:
                return (
                    PresenceState.POTENTIALLY_ABSENT,
                    ChangeType.POTENTIALLY_ABSENT_ASSET,
                    f"Potentially absent ({misses_now} complete non-observation(s) vs {cfg.min_complete_misses_for_confirmed_absent} required); original observations preserved.",
                )

        return (
            PresenceState.NOT_OBSERVED_LATEST,
            ct_default,
            f"Not observed in latest complete collection '{current.snapshot_id}'.",
        )

    @staticmethod
    def classify_present_entity(
        *,
        canonical_id: str,
        entity: SnapshotEntityEntry,
        in_baseline: bool,
        prior_absence_record: Optional[Dict[str, Any]],
    ) -> Tuple[PresenceState, Optional[ChangeType], str]:
        """Distinguish brand new discovery vs reappearance (after absence/non-obs) vs previously known."""
        if in_baseline:
            return (
                PresenceState.PREVIOUSLY_OBSERVED,
                None,
                "Retained from baseline snapshot.",
            )

        if prior_absence_record is not None:
            gap_note = ""
            if prior_absence_record.get("recorded_at"):
                gap_note = f" (previously marked '{prior_absence_record.get('presence_state')}' at {prior_absence_record.get('recorded_at')})"
            ct = (
                ChangeType.NETWORK_SERVICE_REAPPEARED
                if entity.entity_type.lower() in ("port", "network_service")
                else (ChangeType.TECH_RESTORED if entity.entity_type.lower() == "technology" else ChangeType.REAPPEARED_ASSET)
            )
            return (
                PresenceState.REAPPEARED,
                ct,
                f"Existing canonical entity '{entity.canonical_value}' reappeared{gap_note}; linked cleanly to same Stage 43 canonical_id while preserving earlier absence history.",
            )

        et = entity.entity_type.lower()
        ct_new = {
            "hostname": ChangeType.NEW_HOSTNAME,
            "subdomain": ChangeType.NEW_HOSTNAME,
            "root_domain": ChangeType.NEW_HOSTNAME,
            "web_origin": ChangeType.NEW_ORIGIN,
            "url": ChangeType.NEW_URL,
            "web_page": ChangeType.NEW_PAGE,
            "js_asset": ChangeType.NEW_JS_ASSET,
            "static_asset": ChangeType.NEW_STATIC_ASSET,
            "api_endpoint": ChangeType.NEW_API_ENDPOINT,
            "technology": ChangeType.NEW_TECH_DETECTION,
            "port": ChangeType.NEW_PORT_OBSERVATION,
            "network_service": ChangeType.NEW_SERVICE_IDENTIFICATION,
        }.get(et, ChangeType.NEW_ASSET)
        return (
            PresenceState.NEWLY_OBSERVED,
            ct_new,
            f"Newly observed {et} '{entity.canonical_value}' via {entity.source_tools or ['unknown']}.",
        )
