"""
ReconX Stage 41 — Explainable Lifecycle Evaluation & Status Rules Engine.

Strictly separates lifecycle support status from vulnerability/exploitability status,
evaluates published lifecycle dates dynamically against `as_of_date`, honors data freshness
TTL policies, preserves conflicting source claims transparently, and never infers EOL
merely from missing recent releases.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Dict, List, Optional, Tuple

from reconx.core.tech_lifecycle.catalogue import DEFAULT_FRESHNESS_RULES, VendorProductCatalogue
from reconx.core.tech_lifecycle.models import (
    ConflictKind,
    DataFreshnessClass,
    DateConfidenceLevel,
    LifecycleConflictRecord,
    LifecycleEvaluation,
    LifecyclePolicyBranch,
    LifecycleStatus,
    ReleaseHistoryRecord,
    SourceProvenanceRecord,
    TechLifecycleConfig,
    VersionComparisonOutcome,
    VersionIdentificationConfidence,
    VersionObservationRecord,
)
from reconx.core.tech_lifecycle.security import VULNERABILITY_STATUS_NOT_ASSESSED
from reconx.core.tech_lifecycle.version_engine import LifecycleVersionEngine


_VENDOR_TERM_MAP = {
    "current": LifecycleStatus.CURRENT,
    "active": LifecycleStatus.SUPPORTED,
    "active support": LifecycleStatus.SUPPORTED,
    "active lts": LifecycleStatus.SUPPORTED,
    "bugfix": LifecycleStatus.SUPPORTED,
    "supported": LifecycleStatus.SUPPORTED,
    "maintained": LifecycleStatus.SUPPORTED,
    "mainstream support": LifecycleStatus.SUPPORTED,
    "maintenance": LifecycleStatus.MAINTENANCE_ONLY,
    "maintenance lts": LifecycleStatus.MAINTENANCE_ONLY,
    "security": LifecycleStatus.SECURITY_MAINTENANCE_ONLY,
    "security support only": LifecycleStatus.SECURITY_MAINTENANCE_ONLY,
    "lts extended support": LifecycleStatus.SECURITY_MAINTENANCE_ONLY,
    "extended": LifecycleStatus.EXTENDED_SUPPORT,
    "extended support": LifecycleStatus.EXTENDED_SUPPORT,
    "legacy": LifecycleStatus.LEGACY_BUT_SUPPORTED,
    "distro backport maintained": LifecycleStatus.LEGACY_BUT_SUPPORTED,
    "deprecated": LifecycleStatus.DEPRECATED,
    "eos announced": LifecycleStatus.END_OF_SUPPORT_ANNOUNCED,
    "eol": LifecycleStatus.END_OF_LIFE,
    "end-of-life": LifecycleStatus.END_OF_LIFE,
    "end of life": LifecycleStatus.END_OF_LIFE,
    "security_fixes_ended": LifecycleStatus.END_OF_LIFE,
    "unsupported": LifecycleStatus.UNSUPPORTED,
}


def map_vendor_terminology(term: Optional[str]) -> LifecycleStatus:
    clean = (term or "").strip().lower()
    return _VENDOR_TERM_MAP.get(clean, LifecycleStatus.UNKNOWN)


def _parse_iso_date(raw: Optional[str]) -> Optional[date]:
    if not raw or not isinstance(raw, str):
        return None
    try:
        return date.fromisoformat(raw.strip()[:10])
    except ValueError:
        return None


class LifecycleRuleEngine:
    """Transparent, explainable lifecycle rules evaluator cleanly preserving conflicts & uncertainty."""

    def __init__(self, catalogue: VendorProductCatalogue) -> None:
        self.catalogue = catalogue

    def evaluate_all(
        self,
        *,
        session_id: str,
        observations: List[VersionObservationRecord],
        config: TechLifecycleConfig,
        reference_date: Optional[date] = None,
    ) -> Tuple[List[LifecycleEvaluation], List[SourceProvenanceRecord], List[LifecycleConflictRecord]]:
        as_of = reference_date or _parse_iso_date(config.as_of_date) or datetime.now(timezone.utc).date()
        evaluations: List[LifecycleEvaluation] = []
        provenance: List[SourceProvenanceRecord] = []
        conflicts: List[LifecycleConflictRecord] = []

        # Track multiple observations of the same canonical product on the same app for version conflicts!
        versions_by_prod: Dict[str, List[VersionObservationRecord]] = {}
        for o in observations:
            if o.product_id and o.detail.normalized_version:
                versions_by_prod.setdefault(f"{o.application}::{o.product_id}", []).append(o)

        conflicting_prod_keys = {
            k
            for k, lst in versions_by_prod.items()
            if len({x.detail.normalized_version for x in lst if x.detail.normalized_version}) > 1
        }
        for k in conflicting_prod_keys:
            lst = versions_by_prod[k]
            vers = sorted({f"{x.detail.normalized_version} ({x.source_stage})" for x in lst})
            conflicts.append(
                LifecycleConflictRecord(
                    session_id=session_id,
                    product_id=lst[0].product_id or lst[0].canonical_name,
                    conflict_kind=ConflictKind.VERSION_CONFLICT,
                    source_a=lst[0].source_stage,
                    detail_a=str(lst[0].detail.original_version),
                    source_b=lst[-1].source_stage,
                    detail_b=f"Multiple distinct versions observed: {', '.join(vers)}",
                    resolution_note="All conflicting version observations retained transparently.",
                )
            )

        for obs in observations[: max(1, config.max_technologies)]:
            ev, ev_provs, ev_confs = self._evaluate_one(
                session_id=session_id,
                obs=obs,
                config=config,
                as_of=as_of,
                has_obs_version_conflict=(f"{obs.application}::{obs.product_id}" in conflicting_prod_keys),
            )
            evaluations.append(ev)
            provenance.extend(ev_provs)
            conflicts.extend(ev_confs)

        return evaluations, provenance, conflicts

    def _evaluate_one(
        self,
        *,
        session_id: str,
        obs: VersionObservationRecord,
        config: TechLifecycleConfig,
        as_of: date,
        has_obs_version_conflict: bool,
    ) -> Tuple[LifecycleEvaluation, List[SourceProvenanceRecord], List[LifecycleConflictRecord]]:
        prod = self.catalogue.products.get(obs.product_id or "") or self.catalogue.match_product(obs.raw_tech_name)
        product_id = prod.product_id if prod else obs.product_id
        product_name = prod.canonical_name if prod else obs.canonical_name
        vendor_name = prod.vendor_name if prod else "Unknown"

        policies = self.catalogue.get_policies(product_id) if product_id else []
        releases = self.catalogue.get_releases(product_id) if product_id else []
        matched_pol = LifecycleVersionEngine.match_policy_branch(obs.detail, policies) if (prod and policies) else None

        # Check multi-source policy conflicts for the matched branch
        confs: List[LifecycleConflictRecord] = []
        provs: List[SourceProvenanceRecord] = []
        unknown_fields: List[str] = []

        if obs.detail.normalized_version is None:
            unknown_fields.append("detected_version")

        latest_known = _pick_latest_release(policies, releases)
        latest_supported = _pick_latest_supported_release(policies, as_of)
        latest_security = _pick_latest_security_release(policies, as_of)

        if matched_pol is None:
            if obs.detail.normalized_version is None:
                reason = (
                    f"Technology '{product_name}' detected cleanly, but version could not be determined "
                    f"(id_confidence={obs.detail.version_id_confidence.value}); lifecycle status cannot be asserted."
                )
            elif not policies:
                reason = (
                    f"Version '{obs.detail.normalized_version}' parsed for '{product_name}', "
                    f"but zero lifecycle policy records exist in local or refreshed sources; EOL NOT inferred."
                )
            else:
                reason = (
                    f"Detected version '{obs.detail.normalized_version}' for '{product_name}' did not match an explicit "
                    f"branch policy ({', '.join(p.branch_cycle for p in policies[:5])}); EOL NOT guessed."
                )
            unknown_fields.extend(["lifecycle_status", "eol_date", "support_dates"])
            comp, comp_msg = LifecycleVersionEngine.compare_versions(obs.detail, latest_known, latest_supported, None)
            ev = LifecycleEvaluation(
                session_id=session_id,
                obs_id=obs.obs_id,
                product_id=product_id,
                product_name=product_name,
                vendor_name=vendor_name,
                category=prod.category if prod else obs.category,
                application=obs.application,
                detected_version_raw=obs.detail.original_version,
                normalized_version=obs.detail.normalized_version,
                lifecycle_status=LifecycleStatus.UNKNOWN,
                tech_detection_confidence=obs.tech_confidence,
                version_identification_confidence=obs.detail.parsing_confidence,
                version_confidence_label=obs.detail.version_id_confidence,
                lifecycle_data_confidence=0.15 if policies else 0.0,
                date_confidence=DateConfidenceLevel.UNKNOWN,
                freshness_state="unavailable" if not policies else "fresh",
                comparison_result=comp,
                latest_known_release=latest_known,
                latest_supported_release=latest_supported,
                latest_security_release=latest_security,
                vulnerability_status=VULNERABILITY_STATUS_NOT_ASSESSED,
                lifecycle_risk_context="Support status unknown; insufficient branch policy evidence (never treated as vulnerability proof).",
                explanation=f"{reason} {comp_msg}".strip(),
                unknown_fields=sorted(set(unknown_fields)),
                has_conflict=has_obs_version_conflict,
                provenance_count=0,
            )
            return ev, provs, confs

        # Compare multi-source policies for the same branch to preserve conflicts!
        same_branch_pols = [p for p in policies if p.branch_cycle == matched_pol.branch_cycle]
        date_conflict = False
        if len(same_branch_pols) > 1:
            eol_vals = {p.eol_effective_date for p in same_branch_pols if p.eol_effective_date}
            if len(eol_vals) > 1:
                date_conflict = True
                confs.append(
                    LifecycleConflictRecord(
                        session_id=session_id,
                        product_id=product_id or product_name,
                        conflict_kind=ConflictKind.LIFECYCLE_DATE_CONFLICT,
                        source_a=same_branch_pols[0].date_source,
                        detail_a=f"branch {matched_pol.branch_cycle} eol={same_branch_pols[0].eol_effective_date}",
                        source_b=same_branch_pols[1].date_source,
                        detail_b=f"branch {matched_pol.branch_cycle} eol={same_branch_pols[1].eol_effective_date}",
                        resolution_note="Preferring more authoritative official source while flagging conflict.",
                    )
                )

        # Pick best policy (prefer OFFICIALLY_ANNOUNCED / external refreshed over local baseline)
        chosen = sorted(
            same_branch_pols,
            key=lambda p: (
                0 if p.date_confidence == DateConfidenceLevel.OFFICIALLY_ANNOUNCED else 1,
                0 if p.date_source != "local_curated_baseline" else 1,
            ),
        )[0]

        # Freshness TTL inspection
        freshness_state = _compute_freshness_state(chosen, config)
        if freshness_state == "stale" and config.allow_stale_lifecycle_data is False and config.enable_eol_evaluation is not False:
            # Strict freshness mode: refuse asserting active confidence from expired policy without refresh
            chosen_status = LifecycleStatus.UNKNOWN
        elif config.enable_eol_evaluation is False:
            chosen_status = LifecycleStatus.UNKNOWN
        else:
            chosen_status = _evaluate_status_from_dates(chosen, as_of, upcoming_days=config.upcoming_eol_window_days)

        if date_conflict and config.preserve_conflicts is not False:
            # Preserve status disagreement explicitly if sources conflict on active vs EOL
            alt_statuses = {_evaluate_status_from_dates(p, as_of, upcoming_days=config.upcoming_eol_window_days) for p in same_branch_pols}
            if len(alt_statuses) > 1 and config.eol_uncertainty_policy == "conservative_unknown":
                chosen_status = LifecycleStatus.CONFLICTING_INFORMATION

        if not chosen.eol_effective_date:
            unknown_fields.append("eol_effective_date")
        if not chosen.standard_support_end:
            unknown_fields.append("standard_support_end")

        comp, comp_msg = LifecycleVersionEngine.compare_versions(
            obs.detail,
            latest_known or chosen.latest_branch_release,
            latest_supported,
            chosen,
        )

        # Provenance links
        prov = SourceProvenanceRecord(
            session_id=session_id,
            source_type="external_lifecycle_provider" if chosen.date_source != "local_curated_baseline" else "local_catalogue",
            source_name=chosen.date_source,
            source_url=prod.lifecycle_policy_url if prod else None,
            external_provider_id=chosen.date_source if chosen.date_source != "local_curated_baseline" else None,
            confidence_level=chosen.date_confidence.value,
            date_confidence=chosen.date_confidence.value,
            raw_excerpt=f"branch={chosen.branch_cycle} eol={chosen.eol_effective_date} std_end={chosen.standard_support_end}",
            fetched_at=chosen.collected_at,
        )
        provs.append(prov)

        life_conf = _lifecycle_confidence_score(chosen, freshness_state, date_conflict)
        risk_ctx = _build_risk_context(chosen_status, chosen.eol_effective_date, comp)
        expl = (
            f"Evaluated '{product_name}' version '{obs.detail.normalized_version or 'unknown'}' against "
            f"branch '{chosen.branch_cycle}' (source={chosen.date_source}, freshness={freshness_state}, as_of={as_of.isoformat()}): "
            f"status={chosen_status.value}. {comp_msg}"
        )

        ev = LifecycleEvaluation(
            session_id=session_id,
            obs_id=obs.obs_id,
            product_id=product_id,
            product_name=product_name,
            vendor_name=vendor_name,
            category=prod.category if prod else obs.category,
            application=obs.application,
            detected_version_raw=obs.detail.original_version,
            normalized_version=obs.detail.normalized_version,
            policy_id=chosen.policy_id,
            matched_branch=chosen.branch_cycle,
            lifecycle_status=chosen_status,
            tech_detection_confidence=obs.tech_confidence,
            version_identification_confidence=obs.detail.parsing_confidence,
            version_confidence_label=(
                VersionIdentificationConfidence.CONFLICTING_OBSERVATIONS if has_obs_version_conflict else obs.detail.version_id_confidence
            ),
            lifecycle_data_confidence=life_conf,
            date_confidence=chosen.date_confidence,
            freshness_state=freshness_state,
            comparison_result=comp,
            latest_known_release=latest_known or chosen.latest_branch_release,
            latest_supported_release=latest_supported,
            latest_security_release=latest_security,
            initial_release_date=chosen.initial_release_date,
            standard_support_end=chosen.standard_support_end,
            maintenance_support_end=chosen.maintenance_support_end,
            security_support_end=chosen.security_support_end,
            extended_support_end=chosen.extended_support_end,
            eol_announced_date=chosen.eol_announced_date,
            eol_date=chosen.eol_effective_date,
            advisory_present=False,
            vulnerability_status=VULNERABILITY_STATUS_NOT_ASSESSED,
            lifecycle_risk_context=risk_ctx,
            explanation=expl,
            unknown_fields=sorted(set(unknown_fields)),
            has_conflict=(has_obs_version_conflict or date_conflict),
            provenance_count=len(provs),
        )
        for p in provs:
            p.eval_id = ev.eval_id
        for c in confs:
            c.eval_id = ev.eval_id
        return ev, provs, confs


def _evaluate_status_from_dates(pol: LifecyclePolicyBranch, as_of: date, *, upcoming_days: int = 180) -> LifecycleStatus:
    eol_d = _parse_iso_date(pol.eol_effective_date)
    sec_d = _parse_iso_date(pol.security_support_end)
    maint_d = _parse_iso_date(pol.maintenance_support_end)
    std_d = _parse_iso_date(pol.standard_support_end)
    ext_d = _parse_iso_date(pol.extended_support_end)

    if eol_d and as_of >= eol_d:
        if ext_d and as_of < ext_d:
            return LifecycleStatus.EXTENDED_SUPPORT
        return LifecycleStatus.END_OF_LIFE

    if std_d and as_of >= std_d:
        if maint_d and as_of < maint_d:
            return LifecycleStatus.MAINTENANCE_ONLY
        if sec_d and as_of < sec_d:
            mapped_term = map_vendor_terminology(pol.vendor_terminology) if pol.vendor_terminology else LifecycleStatus.UNKNOWN
            if mapped_term == LifecycleStatus.MAINTENANCE_ONLY or pol.lifecycle_status == LifecycleStatus.MAINTENANCE_ONLY:
                return LifecycleStatus.MAINTENANCE_ONLY
            return LifecycleStatus.SECURITY_MAINTENANCE_ONLY
        if maint_d and as_of >= maint_d:
            return LifecycleStatus.END_OF_LIFE

    if eol_d and (eol_d - as_of).days <= upcoming_days:
        if pol.eol_announced_date or std_d:
            return LifecycleStatus.END_OF_SUPPORT_ANNOUNCED

    if pol.vendor_terminology:
        mapped = map_vendor_terminology(pol.vendor_terminology)
        if mapped != LifecycleStatus.UNKNOWN:
            return mapped

    return pol.lifecycle_status


def _compute_freshness_state(pol: LifecyclePolicyBranch, config: TechLifecycleConfig) -> str:
    if config.respect_source_freshness_ttl is False:
        return "fresh"
    now = datetime.now(timezone.utc)
    col = pol.collected_at if pol.collected_at.tzinfo else pol.collected_at.replace(tzinfo=timezone.utc)
    age_s = (now - col).total_seconds()
    if pol.date_source == "local_curated_baseline":
        ttl = config.freshness_local_ttl_seconds
    elif pol.freshness_class == DataFreshnessClass.RELEASE_FEED:
        ttl = config.freshness_release_ttl_seconds
    else:
        ttl = config.freshness_policy_ttl_seconds
    return "stale" if age_s > max(60, ttl) else "fresh"


def _lifecycle_confidence_score(pol: LifecyclePolicyBranch, freshness_state: str, has_conflict: bool) -> float:
    base = {
        DateConfidenceLevel.OFFICIALLY_ANNOUNCED: 0.95,
        DateConfidenceLevel.INDEPENDENTLY_CORROBORATED: 0.92,
        DateConfidenceLevel.PROVIDER_REPORTED: 0.82,
        DateConfidenceLevel.ESTIMATED: 0.45,
        DateConfidenceLevel.UNKNOWN: 0.15,
    }.get(pol.date_confidence, 0.5)
    if freshness_state == "stale":
        base = max(0.20, base - 0.15)
    if has_conflict:
        base = max(0.25, base - 0.25)
    return round(base, 2)


def _pick_latest_release(policies: List[LifecyclePolicyBranch], releases: List[ReleaseHistoryRecord]) -> Optional[str]:
    candidates = [p.latest_branch_release for p in policies if p.latest_branch_release]
    candidates.extend(r.version_str for r in releases if r.version_str)
    if not candidates:
        return None
    best = None
    best_key = (-1, -1, -1)
    for c in candidates:
        det = LifecycleVersionEngine.parse_version(c)
        if det.major is not None:
            k = (det.major, det.minor or 0, det.patch or 0)
            if k > best_key:
                best_key = k
                best = c
    return best or candidates[-1]


def _pick_latest_supported_release(policies: List[LifecyclePolicyBranch], as_of: date) -> Optional[str]:
    supported = []
    for p in policies:
        st = _evaluate_status_from_dates(p, as_of)
        if st in (LifecycleStatus.CURRENT, LifecycleStatus.SUPPORTED, LifecycleStatus.MAINTENANCE_ONLY, LifecycleStatus.SECURITY_MAINTENANCE_ONLY):
            if p.latest_branch_release:
                supported.append(p.latest_branch_release)
    if not supported:
        return None
    best = supported[0]
    best_key = (-1, -1, -1)
    for s in supported:
        det = LifecycleVersionEngine.parse_version(s)
        if det.major is not None:
            k = (det.major, det.minor or 0, det.patch or 0)
            if k > best_key:
                best_key = k
                best = s
    return best


def _pick_latest_security_release(policies: List[LifecyclePolicyBranch], as_of: date) -> Optional[str]:
    sec_rels = []
    for p in policies:
        st = _evaluate_status_from_dates(p, as_of)
        if st in (LifecycleStatus.SECURITY_MAINTENANCE_ONLY, LifecycleStatus.SUPPORTED, LifecycleStatus.CURRENT):
            if p.latest_branch_release:
                sec_rels.append(p.latest_branch_release)
    return _pick_latest_release([], [ReleaseHistoryRecord(product_id="", version_str=s) for s in sec_rels]) if sec_rels else None


def _build_risk_context(status: LifecycleStatus, eol_date: Optional[str], comp: VersionComparisonOutcome) -> str:
    if status in (LifecycleStatus.END_OF_LIFE, LifecycleStatus.UNSUPPORTED):
        return (
            f"Software branch is {status.value} (published EOL: {eol_date or 'recorded'}). Unsupported software may no longer receive "
            "vendor security updates or patches. Note: vulnerability status and exploitability are NOT assessed by Stage 41."
        )
    if status in (LifecycleStatus.DEPRECATED, LifecycleStatus.END_OF_SUPPORT_ANNOUNCED):
        return (
            f"Support wind-down or deprecation noted ({eol_date or 'pending'}). Plan upgrade verification; "
            "lifecycle status alone does not prove target vulnerability."
        )
    if status in (LifecycleStatus.MAINTENANCE_ONLY, LifecycleStatus.SECURITY_MAINTENANCE_ONLY):
        return "Branch is in maintenance/security-fix-only phase; new feature releases occur on newer branches."
    if comp in (VersionComparisonOutcome.NEWER_RELEASE_AVAILABLE, VersionComparisonOutcome.NEWER_SUPPORTED_RELEASE_AVAILABLE):
        return "Supported branch, though a newer release exists; outdated version does not by itself imply exploitability."
    return "Currently supported per recorded lifecycle schedule; no vulnerability inference applied."
