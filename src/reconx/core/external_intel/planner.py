"""
ReconX Stage 40 — Provider-Independent Unified Query Planner (`UnifiedQueryPlanner`).

Evaluates target scope, privacy disclosures, provider capability match, enabled state,
credential availability, cache hits, and quota/circuit limits before execution.
Dry-run (`dry_run=True`) guarantees zero outbound HTTP requests.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Set, Tuple

from reconx.core.external_intel.cache import ExternalIntelCache
from reconx.core.external_intel.models import (
    ExternalIntelConfig,
    PrivacyDisclosureRecord,
    ProviderCategory,
    ProviderProfile,
    QueryPlan,
    QueryPlanItem,
    QueryType,
)
from reconx.core.external_intel.providers.registry import ExternalProviderRegistry
from reconx.core.external_intel.quota import QuotaRateLimitManager
from reconx.core.external_intel.secrets_vault import LocalSecretVault
from reconx.core.external_intel.security import (
    ScopeBoundaryViolationError,
    check_public_submission_gate,
    validate_outbound_identifier,
)


def _cat_toggle_enabled(cat: ProviderCategory, cfg: ExternalIntelConfig) -> bool:
    mp = {
        ProviderCategory.DOMAIN_SUBDOMAIN: cfg.enable_domain_providers,
        ProviderCategory.DNS_INTELLIGENCE: cfg.enable_dns_providers,
        ProviderCategory.IP_ASN: cfg.enable_ip_asn_providers,
        ProviderCategory.CERTIFICATE_TRANSPARENCY: cfg.enable_ct_providers,
        ProviderCategory.INTERNET_ASSET: cfg.enable_asset_providers,
        ProviderCategory.URL_HISTORICAL: cfg.enable_url_history_providers,
        ProviderCategory.REPUTATION_THREAT: cfg.enable_reputation_providers,
        ProviderCategory.TECHNOLOGY_INFRA: cfg.enable_tech_infra_providers,
    }
    return mp.get(cat, True) is not False


class UnifiedQueryPlanner:
    """Produces deterministic, scope-validated query plans for execution or dry-run preview."""

    def __init__(
        self,
        registry: ExternalProviderRegistry,
        vault: LocalSecretVault,
        cache: ExternalIntelCache,
        quota_mgr: QuotaRateLimitManager,
    ) -> None:
        self.registry = registry
        self.vault = vault
        self.cache = cache
        self.quota_mgr = quota_mgr

    def build_plan(
        self,
        *,
        session_id: str,
        target: str,
        query_type: QueryType,
        config: ExternalIntelConfig,
    ) -> Tuple[QueryPlan, List[PrivacyDisclosureRecord], str]:
        selected_filter: Optional[Set[str]] = None
        if config.selected_providers:
            selected_filter = {p.strip().lower() for p in config.selected_providers.split(",") if p.strip()}

        cat_filter: Optional[Set[str]] = None
        if config.selected_categories:
            cat_filter = {c.strip().lower() for c in config.selected_categories.split(",") if c.strip()}

        disclosures: List[PrivacyDisclosureRecord] = []
        items: List[QueryPlanItem] = []
        warnings: List[str] = []

        # Step 1: Validate outbound identifier & scope BEFORE consulting any provider
        try:
            norm_ident, ident_kind = validate_outbound_identifier(target, query_type, config)
        except ScopeBoundaryViolationError as exc:
            disclosures.append(
                PrivacyDisclosureRecord(
                    session_id=session_id,
                    provider_id="*",
                    submitted_identifier=target[:128],
                    identifier_kind="blocked",
                    confirmed_by_operator=False,
                    retention_warning="Blocked by ReconX local-first privacy/scope boundary.",
                    blocked=True,
                    block_reason=str(exc),
                )
            )
            plan = QueryPlan(
                session_id=session_id,
                target=target,
                query_type=query_type,
                dry_run=bool(config.dry_run),
                disclosure_warnings=[str(exc)],
            )
            return plan, disclosures, target

        expected_calls = 0
        cache_hits = 0
        run_budget_left = max(1, config.per_run_request_budget)

        for prof in self.registry.list_profiles():
            if selected_filter and prof.provider_id not in selected_filter:
                continue
            if cat_filter:
                pcats = {prof.primary_category.value} | {c.value for c in prof.secondary_categories}
                if not (pcats & cat_filter):
                    continue

            adapter = self.registry.get_adapter(prof.provider_id)
            if adapter is None:
                items.append(
                    QueryPlanItem(
                        provider_id=prof.provider_id,
                        provider_name=prof.display_name,
                        query_type=query_type,
                        selected=False,
                        skip_reason=f"Reference/unimplemented or non-default provider ({prof.suitability.value}).",
                    )
                )
                continue

            if query_type not in prof.supported_query_types:
                # If caller filtered explicitly to this provider, record explicit unsupported note
                if selected_filter:
                    items.append(
                        QueryPlanItem(
                            provider_id=prof.provider_id,
                            provider_name=prof.display_name,
                            query_type=query_type,
                            selected=False,
                            skip_reason=f"Query type '{query_type.value}' unsupported by provider.",
                        )
                    )
                continue

            if not prof.enabled:
                items.append(
                    QueryPlanItem(
                        provider_id=prof.provider_id,
                        provider_name=prof.display_name,
                        query_type=query_type,
                        selected=False,
                        skip_reason="Provider disabled in registry.",
                    )
                )
                continue

            if prof.is_reused_existing and config.reuse_existing_adapters is False:
                items.append(
                    QueryPlanItem(
                        provider_id=prof.provider_id,
                        provider_name=prof.display_name,
                        query_type=query_type,
                        selected=False,
                        skip_reason="Existing adapter reuse disabled (`reuse_existing_adapters=False`).",
                    )
                )
                continue

            if not _cat_toggle_enabled(prof.primary_category, config):
                items.append(
                    QueryPlanItem(
                        provider_id=prof.provider_id,
                        provider_name=prof.display_name,
                        query_type=query_type,
                        selected=False,
                        skip_reason=f"Category '{prof.primary_category.value}' disabled by parameter.",
                    )
                )
                continue

            # Check public scan / reputation submission privacy gate
            gate_err = check_public_submission_gate(prof.provider_id, norm_ident, query_type, config)
            if gate_err:
                warnings.append(gate_err)
                disclosures.append(
                    PrivacyDisclosureRecord(
                        session_id=session_id,
                        provider_id=prof.provider_id,
                        submitted_identifier=norm_ident,
                        identifier_kind=ident_kind,
                        confirmed_by_operator=False,
                        retention_warning=gate_err,
                        blocked=True,
                        block_reason=gate_err,
                    )
                )
                items.append(
                    QueryPlanItem(
                        provider_id=prof.provider_id,
                        provider_name=prof.display_name,
                        query_type=query_type,
                        selected=False,
                        skip_reason=gate_err,
                        disclosure_note=gate_err,
                    )
                )
                continue

            # Check credential availability
            secret_fields, cred_ref = self.vault.resolve_secret_fields(prof.provider_id)
            cred_ok, cred_err = adapter.validate_configuration(secret_fields)
            if not cred_ok:
                items.append(
                    QueryPlanItem(
                        provider_id=prof.provider_id,
                        provider_name=prof.display_name,
                        query_type=query_type,
                        selected=False,
                        requires_credentials=prof.requires_credentials,
                        credential_available=bool(secret_fields),
                        skip_reason=cred_err,
                    )
                )
                continue

            # Check cache before counting against network quota budget
            will_hit_cache = False
            if config.enable_cache is not False:
                allow_stale = config.stale_result_policy == "flag_and_retain"
                hit_entry, hit_state = self.cache.lookup(
                    prof.provider_id,
                    query_type,
                    norm_ident,
                    force_refresh=bool(config.force_refresh),
                    allow_stale=allow_stale,
                )
                if hit_entry is not None and hit_state in ("hit", "stale"):
                    will_hit_cache = True

            cap = adapter.get_capability(query_type)
            cost = cap.estimated_credit_cost if cap else 1

            if not will_hit_cache:
                if run_budget_left <= 0:
                    items.append(
                        QueryPlanItem(
                            provider_id=prof.provider_id,
                            provider_name=prof.display_name,
                            query_type=query_type,
                            selected=False,
                            requires_credentials=prof.requires_credentials,
                            credential_available=True,
                            skip_reason=f"Per-run request budget ({config.per_run_request_budget}) exhausted.",
                        )
                    )
                    continue

                self.quota_mgr.ensure_provider(
                    prof.provider_id,
                    rpm_limit=prof.default_rpm_limit,
                    daily_limit=prof.default_daily_limit,
                    monthly_limit=prof.default_monthly_limit,
                )
                ok_q, q_err = self.quota_mgr.can_execute(
                    prof.provider_id,
                    cost=cost,
                    respect_limits=config.respect_provider_rate_limits is not False,
                    warning_pct=config.quota_warning_threshold_pct,
                )
                if not ok_q:
                    items.append(
                        QueryPlanItem(
                            provider_id=prof.provider_id,
                            provider_name=prof.display_name,
                            query_type=query_type,
                            selected=False,
                            requires_credentials=prof.requires_credentials,
                            credential_available=True,
                            skip_reason=q_err,
                        )
                    )
                    continue

            disc_note = (
                f"External provider '{prof.display_name}' may receive & log identifier '{norm_ident}' ({ident_kind})."
            )
            disclosures.append(
                PrivacyDisclosureRecord(
                    session_id=session_id,
                    provider_id=prof.provider_id,
                    submitted_identifier=norm_ident,
                    identifier_kind=ident_kind,
                    confirmed_by_operator=bool(config.enable_external_disclosure is not False),
                    retention_warning=prof.terms_notes or disc_note,
                    quota_impact_note=f"0 calls (cache hit)" if will_hit_cache else f"{cost} call/credit(s)",
                    blocked=False,
                )
            )
            if will_hit_cache:
                cache_hits += 1
            else:
                expected_calls += 1
                run_budget_left -= 1

            items.append(
                QueryPlanItem(
                    provider_id=prof.provider_id,
                    provider_name=prof.display_name,
                    query_type=query_type,
                    selected=True,
                    will_hit_cache=will_hit_cache,
                    expected_requests=0 if will_hit_cache else 1,
                    requires_credentials=prof.requires_credentials,
                    credential_available=bool(secret_fields),
                    estimated_quota_impact=0 if will_hit_cache else cost,
                    disclosure_note=disc_note,
                )
            )

        plan = QueryPlan(
            session_id=session_id,
            target=norm_ident,
            query_type=query_type,
            dry_run=bool(config.dry_run),
            expected_calls=expected_calls,
            cache_hits=cache_hits,
            items=items,
            disclosure_warnings=warnings,
        )
        return plan, disclosures, norm_ident
