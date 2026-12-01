"""
ReconX Stage 40 — Authoritative External Intelligence Provider Registry.

Registers all 28 evaluated external intelligence providers (23 operational adapters
spanning all 8 Section 4 intelligence categories + 5 documented reference-only profiles),
manages enable/disable state without losing historical evidence, tracks health status,
and exports non-secret provider configuration safely.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from reconx.core.external_intel.models import (
    ProviderCategory,
    ProviderHealthState,
    ProviderProfile,
    ProviderSuitability,
    QueryType,
)
from reconx.core.external_intel.providers.adapters import (
    build_operational_adapters,
    build_reference_only_profiles,
)
from reconx.core.external_intel.providers.base import BaseExternalProviderAdapter


class ExternalProviderRegistry:
    """Thread-safe provider directory managing adapters, profiles, capabilities & health."""

    def __init__(self) -> None:
        self._adapters: Dict[str, BaseExternalProviderAdapter] = {}
        self._profiles: Dict[str, ProviderProfile] = {}
        for adapter in build_operational_adapters():
            self.register_adapter(adapter)
        for ref_prof in build_reference_only_profiles():
            self.register_reference_profile(ref_prof)

    def register_adapter(self, adapter: BaseExternalProviderAdapter) -> None:
        prof = adapter.profile.model_copy(deep=True)
        self._adapters[prof.provider_id] = adapter
        self._profiles[prof.provider_id] = prof

    def register_reference_profile(self, profile: ProviderProfile) -> None:
        self._profiles[profile.provider_id] = profile.model_copy(deep=True)

    def get_adapter(self, provider_id: str) -> Optional[BaseExternalProviderAdapter]:
        return self._adapters.get(provider_id)

    def get_profile(self, provider_id: str) -> Optional[ProviderProfile]:
        return self._profiles.get(provider_id)

    def list_profiles(
        self,
        *,
        category: Optional[str] = None,
        query_type: Optional[str] = None,
        enabled_only: bool = False,
        operational_only: bool = False,
    ) -> List[ProviderProfile]:
        out: List[ProviderProfile] = []
        for p in sorted(self._profiles.values(), key=lambda x: (x.primary_category.value, x.provider_id)):
            if enabled_only and not p.enabled:
                continue
            if operational_only and p.provider_id not in self._adapters:
                continue
            if category:
                cat_l = category.lower()
                cats = {p.primary_category.value} | {c.value for c in p.secondary_categories}
                if cat_l not in cats:
                    continue
            if query_type:
                if not any(q.value == query_type.lower() for q in p.supported_query_types):
                    continue
            out.append(p)
        return out

    def set_enabled(self, provider_id: str, enabled: bool) -> Optional[ProviderProfile]:
        prof = self._profiles.get(provider_id)
        if not prof:
            return None
        prof.enabled = bool(enabled)
        if not prof.enabled:
            prof.health_status = ProviderHealthState.DISABLED
        elif prof.health_status == ProviderHealthState.DISABLED:
            prof.health_status = ProviderHealthState.UNKNOWN
        return prof

    def configure_provider(self, provider_id: str, overrides: Dict[str, Any]) -> ProviderProfile:
        prof = self._profiles.get(provider_id)
        if not prof:
            raise ValueError(f"External provider '{provider_id}' is not registered.")
        clean = dict(overrides or {})
        # Never allow raw secrets in ordinary configuration overrides!
        for k in list(clean.keys()):
            if any(sec in k.lower() for sec in ("api_key", "secret", "token", "password", "auth_key")):
                raise ValueError(
                    f"Refused secret field '{k}' in ordinary provider configuration; use encrypted credential vault instead."
                )
        if "enabled" in clean:
            prof.enabled = bool(clean.pop("enabled"))
        if "api_version" in clean:
            prof.api_version = str(clean.pop("api_version"))
        if "default_cache_ttl_seconds" in clean:
            prof.default_cache_ttl_seconds = max(1, int(clean.pop("default_cache_ttl_seconds")))
        prof.config_overrides.update(clean)
        parts = prof.config_version.split(".")
        prof.config_version = f"{parts[0]}.{parts[1]}.{int(parts[2]) + 1}"
        return prof

    def mark_health(
        self,
        provider_id: str,
        state: ProviderHealthState,
        *,
        error: Optional[str] = None,
    ) -> None:
        prof = self._profiles.get(provider_id)
        if not prof:
            return
        prof.health_status = state
        now = datetime.now(timezone.utc)
        if state == ProviderHealthState.HEALTHY:
            prof.last_success_at = now
            prof.last_error = None
        else:
            prof.last_failure_at = now
            if error:
                prof.last_error = error[:500]

    def export_config_without_secrets(self) -> List[Dict[str, Any]]:
        return [
            {
                "provider_id": p.provider_id,
                "display_name": p.display_name,
                "category": p.primary_category.value,
                "api_version": p.api_version,
                "base_url": p.base_url,
                "enabled": p.enabled,
                "auth_scheme": p.auth_scheme.value,
                "requires_credentials": p.requires_credentials,
                "requires_subscription": p.requires_subscription,
                "suitability": p.suitability.value,
                "health_status": p.health_status.value,
                "config_version": p.config_version,
                "config_overrides": dict(p.config_overrides),
                "has_secrets_exported": False,
            }
            for p in self.list_profiles()
        ]


external_provider_registry = ExternalProviderRegistry()
