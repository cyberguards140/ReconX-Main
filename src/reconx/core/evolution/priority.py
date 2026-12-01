"""
ReconX Stage 45 — Explainable Non-Vulnerability Change Prioritization Engine.

Strictly operational intelligence attention ranking:
NEVER infers vulnerability, compromise or exploitability from new ports,
changed versions, or outdated software lifecycle states.
"""

from __future__ import annotations

from typing import Tuple

from reconx.core.evolution.models import ChangeFamily, ChangeType, EvolutionConfig, PriorityClass


class ChangePrioritizer:
    """Assigns documented operational attention tier and structured rationale."""

    @staticmethod
    def assess_priority(
        *,
        change_family: ChangeFamily,
        change_type: ChangeType,
        entity_type: str,
        entity_value: str,
        cfg: EvolutionConfig,
        confidence: float = 0.8,
    ) -> Tuple[PriorityClass, str]:
        if not cfg.enable_change_prioritization:
            return PriorityClass.INFORMATIONAL, "Change prioritization disabled; recorded as informational."

        et_l = entity_type.lower()
        # High/Critical operational infrastructure shifts (non-vulnerability!)
        if change_type in (
            ChangeType.CERTIFICATE_CHANGED,
            ChangeType.CDN_PROVIDER_CHANGED,
            ChangeType.HOSTING_PROVIDER_CHANGED,
            ChangeType.CHANGED_NS,
            ChangeType.CHANGED_MX,
        ):
            tier = PriorityClass.CRITICAL_OPERATIONAL_CHANGE if cfg.priority_profile == "infra_drift_focus" else PriorityClass.HIGH_ATTENTION
            reason = (
                f"What changed: {change_type.value} on '{entity_value}'. "
                f"Why it matters: Infrastructure/authority boundary shifts alter routing or trust dependencies (not a vulnerability claim). "
                f"Assumptions: Requires confirmation of intended operational change window."
            )
            return tier, reason

        if change_type in (
            ChangeType.NEW_PORT_OBSERVATION,
            ChangeType.NEW_SERVICE_IDENTIFICATION,
            ChangeType.NEW_API_ENDPOINT,
            ChangeType.CHANGED_API_SCHEMA,
            ChangeType.NEW_HOSTNAME,
            ChangeType.NEW_ORIGIN,
            ChangeType.CHANGED_A_RECORD,
            ChangeType.CHANGED_CNAME,
            ChangeType.REAPPEARED_ASSET,
            ChangeType.NETWORK_SERVICE_REAPPEARED,
        ):
            boost = cfg.prioritize_public_exposed_surfaces or cfg.priority_profile == "public_surface_focus"
            tier = PriorityClass.HIGH_ATTENTION if boost and confidence >= 0.75 else PriorityClass.MODERATE_ATTENTION
            reason = (
                f"What changed: {change_type.value} detected on {et_l} '{entity_value}' (confidence {confidence:.2f}). "
                f"Why it matters: Observable attack-surface perimeter changed; not assessed for vulnerabilities automatically. "
                f"Next step: Verify authorized scope coverage and inspect corroborating evidence."
            )
            return tier, reason

        if change_type in (
            ChangeType.NEW_TECH_DETECTION,
            ChangeType.TECH_VERSION_CHANGED,
            ChangeType.LIFECYCLE_STATUS_CHANGED,
            ChangeType.MODIFIED_JS_CONTENT,
            ChangeType.NEW_JS_ASSET,
            ChangeType.CHANGED_HTTP_STATUS,
            ChangeType.WAF_DETECTION_CHANGED,
            ChangeType.NEW_RELATIONSHIP,
            ChangeType.RELATIONSHIP_CONTRADICTED,
        ):
            tier = PriorityClass.MODERATE_ATTENTION
            reason = (
                f"What changed: {change_type.value} on '{entity_value}'. "
                f"Why it matters: Stack/lifecycle/content evolution context updated (zero automatic exploitability inference). "
                f"Assumptions: Independent source corroboration strengthens attribution."
            )
            return tier, reason

        if change_type in (
            ChangeType.NO_LONGER_OBSERVED,
            ChangeType.PORT_NO_LONGER_OBSERVED,
            ChangeType.URL_NO_LONGER_OBSERVED,
            ChangeType.RELATIONSHIP_NO_LONGER_OBSERVED,
            ChangeType.CHANGED_TTL,
            ChangeType.CHANGED_RESPONSE_HEADERS,
        ):
            tier = PriorityClass.LOW_ATTENTION
            reason = (
                f"What changed: {change_type.value} on '{entity_value}'. "
                f"Why it matters: Observation absence or metadata drift requires multi-run confirmation before treating as permanent removal."
            )
            return tier, reason

        return PriorityClass.INFORMATIONAL, f"Informational observation change: {change_type.value} on '{entity_value}'."
