"""
ReconX Stage 16 — Historical Email Intelligence & Configuration Drift Detection.
Monitors temporal changes in MX routing topologies, SPF policies, DMARC enforcement tiers,
DKIM key rotations, and MTA-STS operational postures.
"""

from __future__ import annotations

import logging
from typing import Sequence

from reconx.core.email.models import (
    EmailChangeRecord,
    EmailInfrastructureDossier,
)

logger = logging.getLogger("reconx.core.email.history")


class EmailHistoryManager:
    """Detects configuration drift and tracks historical state changes across email dossiers."""

    def __init__(self) -> None:
        self._history_cache: dict[str, list[EmailInfrastructureDossier]] = {}

    def record_snapshot(self, dossier: EmailInfrastructureDossier) -> list[EmailChangeRecord]:
        """
        Record a new dossier snapshot for domain and return detected change records.
        """
        clean_domain = dossier.domain.strip().lower().rstrip(".")
        previous_snapshots = self._history_cache.get(clean_domain, [])

        changes: list[EmailChangeRecord] = []
        if previous_snapshots:
            last_dossier = previous_snapshots[-1]
            changes = self.compare_dossiers(last_dossier, dossier)

        # Append to history cache
        if clean_domain not in self._history_cache:
            self._history_cache[clean_domain] = []
        self._history_cache[clean_domain].append(dossier)

        return changes

    def get_history(self, domain: str) -> list[EmailInfrastructureDossier]:
        """Retrieve stored historical snapshots for a domain."""
        clean_domain = domain.strip().lower().rstrip(".")
        return list(self._history_cache.get(clean_domain, []))

    def compare_dossiers(
        self,
        old: EmailInfrastructureDossier,
        new: EmailInfrastructureDossier,
    ) -> list[EmailChangeRecord]:
        """
        Compare two historical dossiers and identify configuration drift.
        """
        domain = new.domain
        changes: list[EmailChangeRecord] = []

        # 1. Compare MX Hosts
        old_mx_map = {m.hostname: m.preference for m in old.mx_hosts}
        new_mx_map = {m.hostname: m.preference for m in new.mx_hosts}

        added_mx = set(new_mx_map.keys()) - set(old_mx_map.keys())
        removed_mx = set(old_mx_map.keys()) - set(new_mx_map.keys())

        if added_mx or removed_mx:
            changes.append(
                EmailChangeRecord(
                    domain=domain,
                    change_type="MX_ROUTING_CHANGED",
                    previous_value=[{"host": h, "pref": p} for h, p in old_mx_map.items()],
                    current_value=[{"host": h, "pref": p} for h, p in new_mx_map.items()],
                )
            )

        # 2. Compare SPF Policy
        old_spf_raw = old.spf_policy.raw_record if old.spf_policy else None
        new_spf_raw = new.spf_policy.raw_record if new.spf_policy else None

        if old_spf_raw != new_spf_raw:
            changes.append(
                EmailChangeRecord(
                    domain=domain,
                    change_type="SPF_POLICY_MODIFIED",
                    previous_value=old_spf_raw,
                    current_value=new_spf_raw,
                )
            )

        old_lookups = old.spf_policy.dns_lookup_count if old.spf_policy else 0
        new_lookups = new.spf_policy.dns_lookup_count if new.spf_policy else 0
        if old_lookups != new_lookups:
            changes.append(
                EmailChangeRecord(
                    domain=domain,
                    change_type="SPF_LOOKUPS_CHANGED",
                    previous_value=old_lookups,
                    current_value=new_lookups,
                )
            )

        # 3. Compare DMARC Policy
        old_dmarc_mode = old.dmarc_policy.policy.value if old.dmarc_policy else None
        new_dmarc_mode = new.dmarc_policy.policy.value if new.dmarc_policy else None

        if old_dmarc_mode != new_dmarc_mode:
            changes.append(
                EmailChangeRecord(
                    domain=domain,
                    change_type="DMARC_POLICY_TRANSITION",
                    previous_value=old_dmarc_mode,
                    current_value=new_dmarc_mode,
                )
            )

        # 4. Compare DKIM Keys
        old_selectors = {k.selector: k.key_bits_approx for k in old.dkim_keys}
        new_selectors = {k.selector: k.key_bits_approx for k in new.dkim_keys}

        if old_selectors != new_selectors:
            changes.append(
                EmailChangeRecord(
                    domain=domain,
                    change_type="DKIM_SELECTORS_CHANGED",
                    previous_value=old_selectors,
                    current_value=new_selectors,
                )
            )

        # 5. Compare MTA-STS
        old_mta_mode = old.mta_sts.policy_mode.value if old.mta_sts else None
        new_mta_mode = new.mta_sts.policy_mode.value if new.mta_sts else None

        if old_mta_mode != new_mta_mode:
            changes.append(
                EmailChangeRecord(
                    domain=domain,
                    change_type="MTA_STS_MODE_TRANSITION",
                    previous_value=old_mta_mode,
                    current_value=new_mta_mode,
                )
            )

        return changes


# Global singleton instance
email_history_manager = EmailHistoryManager()
