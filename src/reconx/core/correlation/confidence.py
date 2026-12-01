"""
ReconX Stage 44 — Source Independence Lineage & Explainable Confidence Engine.

Prevents inflated confidence from repeated runs of the same tool or republished datasets,
records full mathematical breakdowns per assessment, and distinguishes observation from inference.
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any, Dict, Iterable, List, Optional, Tuple

from reconx.core.correlation.models import (
    ConfidenceCategory,
    EpistemicClass,
    RelationshipEvidenceItem,
)

# Canonical upstream lineage table to prevent republished/derived datasets
# from counting as independent corroboration.
SOURCE_LINEAGE_CATALOG: Dict[str, Dict[str, Any]] = {
    "crtsh": {"upstream_origin": "ct_public_logs", "reliability": 0.80, "is_aggregator": False},
    "certspotter": {"upstream_origin": "ct_public_logs", "reliability": 0.82, "is_aggregator": False},
    "subfinder:crtsh": {"upstream_origin": "ct_public_logs", "reliability": 0.80, "is_aggregator": True},
    "waybackurls": {"upstream_origin": "internet_archive_cdx", "reliability": 0.72, "is_aggregator": True},
    "gau": {"upstream_origin": "internet_archive_cdx", "reliability": 0.72, "is_aggregator": True},
    "wayback": {"upstream_origin": "internet_archive_cdx", "reliability": 0.72, "is_aggregator": True},
    "dnsx": {"upstream_origin": "live_dns_resolver", "reliability": 0.94, "is_aggregator": False},
    "httpx": {"upstream_origin": "live_http_probe", "reliability": 0.93, "is_aggregator": False},
    "nmap": {"upstream_origin": "live_network_probe", "reliability": 0.94, "is_aggregator": False},
    "naabu": {"upstream_origin": "live_network_probe", "reliability": 0.91, "is_aggregator": False},
    "katana": {"upstream_origin": "live_web_crawler", "reliability": 0.90, "is_aggregator": False},
    "js_discovery": {"upstream_origin": "stage32_js_inventory", "reliability": 0.88, "is_aggregator": False},
    "js_endpoints": {"upstream_origin": "stage33_js_static_ast", "reliability": 0.87, "is_aggregator": False},
    "api_intel": {"upstream_origin": "stage34_api_normalizer", "reliability": 0.89, "is_aggregator": False},
    "api_schema": {"upstream_origin": "stage35_openapi_spec", "reliability": 0.92, "is_aggregator": False},
    "api_parameters": {"upstream_origin": "stage36_param_intel", "reliability": 0.88, "is_aggregator": False},
    "app_communication": {"upstream_origin": "stage37_comm_mapper", "reliability": 0.88, "is_aggregator": False},
    "tech_intel": {"upstream_origin": "stage38_tech_fp", "reliability": 0.84, "is_aggregator": False},
    "infra_intel": {"upstream_origin": "stage39_infra_fp", "reliability": 0.86, "is_aggregator": False},
    "external_intel": {"upstream_origin": "stage40_external_provider", "reliability": 0.75, "is_aggregator": True},
    "tech_lifecycle": {"upstream_origin": "stage41_lifecycle_catalog", "reliability": 0.90, "is_aggregator": False},
    "tool_health": {"upstream_origin": "stage42_local_health", "reliability": 0.96, "is_aggregator": False},
    "shodan": {"upstream_origin": "shodan_internetdb", "reliability": 0.78, "is_aggregator": True},
    "virustotal": {"upstream_origin": "virustotal_passive_dns", "reliability": 0.76, "is_aggregator": True},
    "securitytrails": {"upstream_origin": "securitytrails_passive_dns", "reliability": 0.77, "is_aggregator": True},
    "urlscan": {"upstream_origin": "urlscan_sandbox", "reliability": 0.79, "is_aggregator": False},
    "manual": {"upstream_origin": "operator_manual", "reliability": 0.90, "is_aggregator": False},
}

_DIRECTNESS_BASE: Dict[EpistemicClass, float] = {
    EpistemicClass.DIRECTLY_OBSERVED: 0.86,
    EpistemicClass.DERIVED: 0.78,
    EpistemicClass.SOURCE_REPORTED: 0.68,
    EpistemicClass.INFERRED: 0.58,
    EpistemicClass.PROBABLE: 0.50,
    EpistemicClass.HYPOTHETICAL: 0.32,
    EpistemicClass.CONFLICTING: 0.40,
    EpistemicClass.UNVERIFIED: 0.35,
}


def resolve_upstream_origin(
    source_tool: str,
    source_provider: Optional[str] = None,
    explicit_origin: Optional[str] = None,
) -> Tuple[str, float, bool]:
    """Return (canonical_upstream_origin, reliability_weight, is_aggregator)."""
    if explicit_origin and explicit_origin.strip():
        origin = explicit_origin.strip().lower()
        info = SOURCE_LINEAGE_CATALOG.get(origin) or SOURCE_LINEAGE_CATALOG.get(source_tool.strip().lower(), {})
        return origin, float(info.get("reliability", 0.82)), bool(info.get("is_aggregator", False))

    cand = (source_provider or source_tool or "unknown").strip().lower()
    if cand in SOURCE_LINEAGE_CATALOG:
        info = SOURCE_LINEAGE_CATALOG[cand]
        return str(info["upstream_origin"]), float(info["reliability"]), bool(info["is_aggregator"])
    tool_l = (source_tool or "unknown").strip().lower()
    if tool_l in SOURCE_LINEAGE_CATALOG:
        info = SOURCE_LINEAGE_CATALOG[tool_l]
        return str(info["upstream_origin"]), float(info["reliability"]), bool(info["is_aggregator"])
    return f"tool:{tool_l}", 0.78, False


def score_relationship(
    *,
    epistemic_class: EpistemicClass,
    evidence_items: Iterable[RelationshipEvidenceItem],
    base_rule_confidence: float = 0.85,
    has_conflicts: bool = False,
    weak_single_header: bool = False,
    stale_only: bool = False,
    dedup_same_source_repeats: bool = True,
    now: Optional[datetime] = None,
) -> Tuple[float, ConfidenceCategory, int, Dict[str, Any]]:
    """
    Compute documented, deterministic confidence score & category with full math breakdown.
    Same-source repeats yield ZERO independent corroboration bonus.
    """
    items = list(evidence_items)
    ts_now = now or datetime.now(timezone.utc)
    if not items:
        return 0.15, ConfidenceCategory.UNVERIFIED, 0, {"reason": "no_evidence_items"}

    base = _DIRECTNESS_BASE.get(epistemic_class, 0.55)
    origin_groups: Dict[str, RelationshipEvidenceItem] = {}
    for ev in items:
        orig = ev.upstream_origin.strip().lower() if ev.upstream_origin else resolve_upstream_origin(ev.source_tool, ev.source_provider)[0]
        if orig not in origin_groups or ev.reliability > origin_groups[orig].reliability:
            origin_groups[orig] = ev

    independent_count = len(origin_groups) if dedup_same_source_repeats else len(items)
    avg_rel = sum(ev.reliability for ev in origin_groups.values()) / max(1, len(origin_groups))

    # Bonus strictly limited to genuinely distinct upstream origins
    corroboration_bonus = min(0.14, 0.08 * math.log1p(max(0, independent_count - 1)))
    reliability_adj = (avg_rel - 0.75) * 0.20 + (base_rule_confidence - 0.80) * 0.12

    # Recency factor
    newest = max(
        (ev.observed_at if ev.observed_at.tzinfo else ev.observed_at.replace(tzinfo=timezone.utc))
        for ev in items
    )
    age_days = max(0.0, (ts_now - newest).total_seconds() / 86400.0)
    recency_penalty = 0.0
    if stale_only or age_days > 180:
        recency_penalty = -0.15
    elif age_days > 90:
        recency_penalty = -0.07

    conflict_penalty = -0.22 if has_conflicts else 0.0
    weak_cap = 0.48 if (weak_single_header and independent_count < 2) else 1.0

    raw_score = base + corroboration_bonus + reliability_adj + recency_penalty + conflict_penalty
    final_score = round(max(0.05, min(0.99, min(weak_cap, raw_score))), 4)

    if has_conflicts:
        category = ConfidenceCategory.CONFLICTING
    elif epistemic_class == EpistemicClass.UNVERIFIED or (weak_single_header and independent_count < 2):
        category = ConfidenceCategory.LOW if final_score >= 0.35 else ConfidenceCategory.UNVERIFIED
    elif epistemic_class == EpistemicClass.DIRECTLY_OBSERVED and final_score >= 0.85:
        category = ConfidenceCategory.CONFIRMED_DIRECT if independent_count == 1 else ConfidenceCategory.STRONGLY_CORROBORATED
    elif independent_count >= 2 and final_score >= 0.82:
        category = ConfidenceCategory.STRONGLY_CORROBORATED
    elif final_score >= 0.78:
        category = ConfidenceCategory.HIGH
    elif final_score >= 0.55:
        category = ConfidenceCategory.MODERATE
    elif final_score >= 0.30:
        category = ConfidenceCategory.LOW
    else:
        category = ConfidenceCategory.UNVERIFIED

    breakdown = {
        "epistemic_base": round(base, 4),
        "independent_origins": sorted(origin_groups.keys()),
        "independent_source_count": independent_count,
        "total_observations": len(items),
        "same_source_repeats_collapsed": max(0, len(items) - len(origin_groups)),
        "avg_source_reliability": round(avg_rel, 4),
        "corroboration_bonus": round(corroboration_bonus, 4),
        "reliability_adjustment": round(reliability_adj, 4),
        "recency_age_days": round(age_days, 2),
        "recency_penalty": round(recency_penalty, 4),
        "conflict_penalty": round(conflict_penalty, 4),
        "weak_header_cap": weak_cap if weak_cap < 1.0 else None,
        "final_score": final_score,
        "category": category.value,
    }
    return final_score, category, independent_count, breakdown
