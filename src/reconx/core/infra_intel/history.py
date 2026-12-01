"""
ReconX Stage 39 — Historical Infrastructure Snapshots & Rule-Version-Aware Diff Engine.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Dict, List

from reconx.core.infra_intel.models import (
    AsnIpAssociationRecord,
    DnsCnameChainRecord,
    InfraChangeRecord,
    InfraChangeType,
    InfraClassificationRecord,
    InfraDiffReport,
    InfraSnapshot,
    TlsCorrelationRecord,
)


class InfraHistoryTracker:
    """Produces SHA-256 infrastructure snapshots and tracks provider/IP/ASN/CNAME/cert drift."""

    @staticmethod
    def build_digest(
        classifications: List[InfraClassificationRecord],
        dns_chains: List[DnsCnameChainRecord],
        asn_ips: List[AsnIpAssociationRecord],
        tls_corrs: List[TlsCorrelationRecord],
    ) -> Dict[str, Any]:
        cls_map: Dict[str, Any] = {}
        for c in classifications:
            key = f"{c.domain}::{c.infra_role.value}::{c.provider_id}"
            cls_map[key] = {
                "provider_id": c.provider_id,
                "provider_name": c.provider_name,
                "infra_role": c.infra_role.value,
                "waf_state": c.waf_state.value,
                "origin_edge_state": c.origin_edge_state.value,
                "confidence": c.confidence,
                "is_false_positive": c.is_false_positive,
            }

        dom_ips: Dict[str, List[str]] = {}
        dom_asns: Dict[str, List[int]] = {}
        for r in asn_ips:
            dom_ips.setdefault(r.domain, []).append(r.ip_address)
            if r.asn:
                dom_asns.setdefault(r.domain, []).append(r.asn)

        dom_cnames: Dict[str, Optional[str]] = {ch.domain: ch.final_target for ch in dns_chains}
        dom_certs: Dict[str, Optional[str]] = {tc.domain: tc.cert_sha256 for tc in tls_corrs}

        return {
            "classifications": dict(sorted(cls_map.items())),
            "ips": {k: sorted(set(v)) for k, v in sorted(dom_ips.items())},
            "asns": {k: sorted(set(v)) for k, v in sorted(dom_asns.items())},
            "cnames": dict(sorted(dom_cnames.items())),
            "certs": dict(sorted(dom_certs.items())),
        }

    def create_snapshot(
        self,
        session_id: str,
        target: str,
        classifications: List[InfraClassificationRecord],
        dns_chains: List[DnsCnameChainRecord],
        asn_ips: List[AsnIpAssociationRecord],
        tls_corrs: List[TlsCorrelationRecord],
        ruleset_version: str = "3.9.0",
    ) -> InfraSnapshot:
        active = [c for c in classifications if not c.is_false_positive]
        digest = self.build_digest(active, dns_chains, asn_ips, tls_corrs)
        sha = hashlib.sha256(json.dumps(digest, sort_keys=True, default=str).encode("utf-8")).hexdigest()
        canon_key = hashlib.sha256(target.strip().lower().encode("utf-8")).hexdigest()[:24]
        return InfraSnapshot(
            session_id=session_id,
            target=target,
            canonical_key=canon_key,
            ruleset_version=ruleset_version,
            content_sha256=sha,
            total_classifications=len(active),
            digest=digest,
            created_at=datetime.now(timezone.utc),
        )

    def compare_snapshots(self, baseline: InfraSnapshot, current: InfraSnapshot) -> InfraDiffReport:
        d1 = baseline.digest or {}
        d2 = current.digest or {}
        c1, c2 = d1.get("classifications", {}), d2.get("classifications", {})
        rule_changed = baseline.ruleset_version != current.ruleset_version
        changes: List[InfraChangeRecord] = []

        counts = {
            "newly": 0,
            "removed": 0,
            "prov": 0,
            "ip": 0,
            "asn": 0,
            "dns": 0,
            "cert": 0,
            "reclass": 0,
        }

        if rule_changed:
            changes.append(
                InfraChangeRecord(
                    baseline_snapshot_id=baseline.snapshot_id,
                    current_snapshot_id=current.snapshot_id,
                    target=current.target,
                    subject_identity="ruleset_version",
                    change_type=InfraChangeType.RULE_UPDATED,
                    field_changed="ruleset_version",
                    before_summary=baseline.ruleset_version,
                    after_summary=current.ruleset_version,
                    rule_version_changed=True,
                )
            )

        k1, k2 = set(c1.keys()), set(c2.keys())
        for ak in sorted(k2 - k1):
            counts["newly"] += 1
            changes.append(
                InfraChangeRecord(
                    baseline_snapshot_id=baseline.snapshot_id,
                    current_snapshot_id=current.snapshot_id,
                    target=current.target,
                    subject_identity=ak,
                    change_type=InfraChangeType.NEWLY_OBSERVED,
                    field_changed="provider_classification",
                    after_summary=f"{c2[ak].get('provider_name')} ({c2[ak].get('infra_role')})",
                    rule_version_changed=rule_changed,
                )
            )
        for rk in sorted(k1 - k2):
            counts["removed"] += 1
            changes.append(
                InfraChangeRecord(
                    baseline_snapshot_id=baseline.snapshot_id,
                    current_snapshot_id=current.snapshot_id,
                    target=current.target,
                    subject_identity=rk,
                    change_type=InfraChangeType.NO_LONGER_OBSERVED,
                    field_changed="provider_classification",
                    before_summary=f"{c1[rk].get('provider_name')} ({c1[rk].get('infra_role')})",
                    after_summary="no_longer_observed",
                    rule_version_changed=rule_changed,
                )
            )

        for ck in sorted(k1 & k2):
            v1, v2 = c1[ck], c2[ck]
            if v1.get("waf_state") != v2.get("waf_state") or v1.get("origin_edge_state") != v2.get("origin_edge_state"):
                counts["reclass"] += 1
                changes.append(
                    InfraChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=ck,
                        change_type=InfraChangeType.RECLASSIFIED,
                        field_changed="waf_or_origin_state",
                        before_summary=f"{v1.get('waf_state')}|{v1.get('origin_edge_state')}",
                        after_summary=f"{v2.get('waf_state')}|{v2.get('origin_edge_state')}",
                        rule_version_changed=rule_changed,
                    )
                )

        # IP / ASN / CNAME / Cert per domain changes
        ips1, ips2 = d1.get("ips", {}), d2.get("ips", {})
        for dom in sorted(set(ips1) | set(ips2)):
            if ips1.get(dom, []) != ips2.get(dom, []):
                counts["ip"] += 1
                changes.append(
                    InfraChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=dom,
                        change_type=InfraChangeType.IP_CHANGED,
                        field_changed="resolved_ips",
                        before_summary=", ".join(ips1.get(dom, [])),
                        after_summary=", ".join(ips2.get(dom, [])),
                        rule_version_changed=rule_changed,
                    )
                )

        asns1, asns2 = d1.get("asns", {}), d2.get("asns", {})
        for dom in sorted(set(asns1) | set(asns2)):
            if asns1.get(dom, []) != asns2.get(dom, []):
                counts["asn"] += 1
                changes.append(
                    InfraChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=dom,
                        change_type=InfraChangeType.ASN_CHANGED,
                        field_changed="asns",
                        before_summary=str(asns1.get(dom, [])),
                        after_summary=str(asns2.get(dom, [])),
                        rule_version_changed=rule_changed,
                    )
                )

        cn1, cn2 = d1.get("cnames", {}), d2.get("cnames", {})
        for dom in sorted(set(cn1) | set(cn2)):
            if cn1.get(dom) != cn2.get(dom):
                counts["dns"] += 1
                changes.append(
                    InfraChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=dom,
                        change_type=InfraChangeType.DNS_CHAIN_CHANGED,
                        field_changed="final_cname",
                        before_summary=str(cn1.get(dom) or ""),
                        after_summary=str(cn2.get(dom) or ""),
                        rule_version_changed=rule_changed,
                    )
                )

        tc1, tc2 = d1.get("certs", {}), d2.get("certs", {})
        for dom in sorted(set(tc1) | set(tc2)):
            if tc1.get(dom) != tc2.get(dom):
                counts["cert"] += 1
                changes.append(
                    InfraChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=dom,
                        change_type=InfraChangeType.CERTIFICATE_CHANGED,
                        field_changed="cert_sha256",
                        before_summary=str(tc1.get(dom) or "")[:16],
                        after_summary=str(tc2.get(dom) or "")[:16],
                        rule_version_changed=rule_changed,
                    )
                )

        return InfraDiffReport(
            baseline_snapshot_id=baseline.snapshot_id,
            current_snapshot_id=current.snapshot_id,
            target=current.target,
            baseline_ruleset_version=baseline.ruleset_version,
            current_ruleset_version=current.ruleset_version,
            rule_version_changed=rule_changed,
            total_changes=len(changes),
            newly_observed_count=counts["newly"],
            no_longer_observed_count=counts["removed"],
            provider_changed_count=counts["prov"],
            ip_changed_count=counts["ip"],
            asn_changed_count=counts["asn"],
            dns_chain_changed_count=counts["dns"],
            certificate_changed_count=counts["cert"],
            reclassified_count=counts["reclass"],
            changes=changes,
        )
