"""
ReconX Stage 39 — Multi-Source Infrastructure Correlation, WAF State Machine,
Conservative Origin-vs-Edge Attribution & Conflict Engine.
"""

from __future__ import annotations

import hashlib
from typing import Dict, List, Optional, Set, Tuple

from reconx.core.infra_intel.ingestion import InfraRawSignal
from reconx.core.infra_intel.models import (
    AsnIpAssociationRecord,
    ClassificationPolicy,
    ConflictKind,
    ConflictingEvidencePolicy,
    DuplicateEvidencePolicy,
    InfraCategory,
    InfraClassificationRecord,
    InfraConfidenceBand,
    InfraConflictRecord,
    InfraEvidenceRecord,
    InfraIntelConfig,
    InfraOverrideRecord,
    OriginEdgeState,
    OverrideAction,
    ProxyConfidenceState,
    TlsCorrelationRecord,
    WafDetectionState,
)


class InfraCorrelator:
    """Correlates DNS, ASN/CIDR, HTTP, TLS & Stage 38 signals into explainable infrastructure classifications."""

    def correlate(
        self,
        *,
        session_id: str,
        config: InfraIntelConfig,
        raw_signals: List[InfraRawSignal],
        asn_ips: List[AsnIpAssociationRecord],
        tls_corrs: List[TlsCorrelationRecord],
        overrides: List[InfraOverrideRecord],
        ruleset_version: str = "3.9.0",
    ) -> Tuple[List[InfraClassificationRecord], List[InfraConflictRecord]]:
        buckets: Dict[Tuple[str, str, InfraCategory], Dict] = {}

        # Track CDNs and WAFs seen per domain so CDN-detected-WAF-unknown is cleanly separated
        cdn_domains: Set[str] = set()
        waf_domains: Set[str] = set()

        for dom, app, pid, pname, cat, waf_prod, proxy_prod, ev, ips, asns, cnames, tids, origin_hint in raw_signals:
            if cat == InfraCategory.CDN:
                cdn_domains.add(dom)
            if cat == InfraCategory.WAF:
                waf_domains.add(dom)

            bkey = (
                (dom, pid, cat)
                if config.enable_evidence_correlation is not False
                else (dom, f"{pid}::{ev.evidence_id}", cat)
            )
            b = buckets.setdefault(
                bkey,
                {
                    "domain": dom,
                    "app": app,
                    "provider_id": pid,
                    "provider_name": pname,
                    "category": cat,
                    "waf_product": waf_prod,
                    "proxy_product": proxy_prod,
                    "ev_list": [],
                    "dedup_keys": set(),
                    "ips": set(),
                    "asns": set(),
                    "cnames": set(),
                    "tech_ids": set(),
                    "origin_hints": set(),
                },
            )
            if waf_prod and not b["waf_product"]:
                b["waf_product"] = waf_prod
            if proxy_prod and not b["proxy_product"]:
                b["proxy_product"] = proxy_prod

            dkey = (ev.evidence_source.value, ev.rule_id, ev.source_location)
            if config.duplicate_evidence_policy == DuplicateEvidencePolicy.DEDUP_BY_SOURCE_AND_RULE:
                if dkey in b["dedup_keys"]:
                    continue
                b["dedup_keys"].add(dkey)

            b["ev_list"].append(ev)
            b["ips"].update(ips)
            b["asns"].update(asns)
            b["cnames"].update(cnames)
            b["tech_ids"].update(tids)
            if origin_hint:
                b["origin_hints"].add(origin_hint)

        # Index domain-level origin-vs-edge signals from ASN/IP records & TLS SAN certs
        ip_states_by_dom: Dict[str, Set[OriginEdgeState]] = {}
        for rec in asn_ips:
            ip_states_by_dom.setdefault(rec.domain, set()).add(rec.origin_edge_state)
        shared_tls_doms: Set[str] = {t.domain for t in tls_corrs if t.shared_edge_cert}

        reject_map = {o.classification_id: o for o in overrides if o.action == OverrideAction.REJECT_CLASSIFICATION and o.classification_id}
        provider_override_map = {
            o.provider_id: o for o in overrides if o.action in (OverrideAction.CORRECT_PROVIDER, OverrideAction.CORRECT_ROLE, OverrideAction.ADJUST_CONFIDENCE) and o.provider_id
        }

        records: List[InfraClassificationRecord] = []
        all_conflicts: List[InfraConflictRecord] = []

        # Detect cross-provider CDN contradictions on same domain cleanly
        cdns_per_dom: Dict[str, Set[str]] = {}
        for (dom, pid, cat), _b in buckets.items():
            if cat == InfraCategory.CDN:
                cdns_per_dom.setdefault(dom, set()).add(pid)

        for (dom, pid, cat), b in sorted(buckets.items(), key=lambda x: (x[0][0], x[0][2].value, x[0][1])):
            ev_list: List[InfraEvidenceRecord] = b["ev_list"]
            cid = f"icls-{hashlib.sha256(f'{session_id}:{dom}:{cat.value}:{pid}'.encode('utf-8')).hexdigest()[:12]}"
            for ev in ev_list:
                ev.classification_id = cid

            unique_sources: Set[str] = {f"{e.source_stage}:{e.evidence_source.value}" for e in ev_list}
            max_w = max((e.confidence_contribution for e in ev_list), default=0.0)
            bonus = min(0.14, max(0, len(unique_sources) - 1) * 0.05)
            conf = round(min(0.99, max_w + bonus), 3)

            all_spoofable = bool(ev_list) and all(e.is_spoofable for e in ev_list) and len(unique_sources) == 1
            if all_spoofable:
                conf = min(conf, 0.72)

            if config.classification_policy == ClassificationPolicy.MULTI_SOURCE_REQUIRED_HIGH_CONF and len(unique_sources) < 2 and conf < 0.70:
                continue

            # Determine WAF detection state cleanly (CDN != WAF)
            if cat == InfraCategory.WAF:
                has_behavior = any(e.evidence_source.value == "http_waf_behavior" for e in ev_list)
                if b["waf_product"] and (has_behavior or len(unique_sources) >= 2):
                    w_state = WafDetectionState.EXPLICITLY_IDENTIFIED_PRODUCT
                elif has_behavior:
                    w_state = WafDetectionState.WAF_BEHAVIOR_OBSERVED
                elif b["waf_product"]:
                    w_state = WafDetectionState.STRONG_WAF_PROVIDER
                else:
                    w_state = WafDetectionState.SUSPECTED_WAF_PRESENCE
            elif cat == InfraCategory.CDN and dom not in waf_domains:
                w_state = WafDetectionState.CDN_DETECTED_WAF_UNKNOWN
            elif cat == InfraCategory.CDN and dom in waf_domains:
                w_state = WafDetectionState.STRONG_WAF_PROVIDER
            else:
                w_state = WafDetectionState.NO_WAF_EVIDENCE

            # Reverse proxy state
            if cat == InfraCategory.REVERSE_PROXY:
                if b["proxy_product"] and not all_spoofable:
                    p_state = ProxyConfidenceState.DIRECTLY_IDENTIFIED_PROXY
                elif b["proxy_product"]:
                    p_state = ProxyConfidenceState.STRONG_PROXY_INDICATION
                else:
                    p_state = ProxyConfidenceState.GENERIC_PROXY_BEHAVIOR
            else:
                p_state = ProxyConfidenceState.UNKNOWN_PROXY

            # Conservative origin-vs-edge state (never claim origin solely from edge IPs)
            dom_ip_states = ip_states_by_dom.get(dom, set()) | set(b["origin_hints"])
            if OriginEdgeState.ORIGIN_EXPLICITLY_KNOWN in dom_ip_states:
                oe_state = OriginEdgeState.ORIGIN_EXPLICITLY_KNOWN
            elif OriginEdgeState.EDGE_STRONGLY_INDICATED in dom_ip_states and OriginEdgeState.HOSTING_INDICATED in dom_ip_states:
                oe_state = OriginEdgeState.CONFLICTING_EVIDENCE
            elif OriginEdgeState.EDGE_STRONGLY_INDICATED in dom_ip_states or cat == InfraCategory.CDN:
                oe_state = OriginEdgeState.EDGE_STRONGLY_INDICATED
            elif OriginEdgeState.HOSTING_INDICATED in dom_ip_states or cat in (InfraCategory.CLOUD_PROVIDER, InfraCategory.HOSTING_PROVIDER):
                oe_state = OriginEdgeState.HOSTING_INDICATED
            elif dom in shared_tls_doms or OriginEdgeState.SHARED_INFRASTRUCTURE in dom_ip_states:
                oe_state = OriginEdgeState.SHARED_INFRASTRUCTURE
            else:
                oe_state = OriginEdgeState.ORIGIN_UNKNOWN

            rec_conflicts: List[InfraConflictRecord] = []
            if cat == InfraCategory.CDN and len(cdns_per_dom.get(dom, set())) > 1:
                others = sorted(cdns_per_dom[dom] - {pid})
                cf = InfraConflictRecord(
                    session_id=session_id,
                    classification_id=cid,
                    domain=dom,
                    conflict_kind=ConflictKind.PROVIDER_CONTRADICTION,
                    detail_a=f"CDN signal for {pid}",
                    detail_b=f"Contradictory CDN signal(s) on {dom}: {', '.join(others)}",
                    resolution_note="Both CDN candidates preserved without forced collapse.",
                )
                rec_conflicts.append(cf)
                all_conflicts.append(cf)

            if oe_state == OriginEdgeState.CONFLICTING_EVIDENCE:
                cf_oe = InfraConflictRecord(
                    session_id=session_id,
                    classification_id=cid,
                    domain=dom,
                    conflict_kind=ConflictKind.ORIGIN_EDGE_AMBIGUITY,
                    detail_a="Observed IP/evidence matches CDN edge infrastructure",
                    detail_b="Separate observation on same domain indicates direct hosting/cloud prefix",
                    resolution_note="Preserved ambiguity; origin IP is NOT claimed without direct authorization/proof.",
                )
                rec_conflicts.append(cf_oe)
                all_conflicts.append(cf_oe)

            if all_spoofable:
                cf_spf = InfraConflictRecord(
                    session_id=session_id,
                    classification_id=cid,
                    domain=dom,
                    conflict_kind=ConflictKind.SPOOF_SUSPICION,
                    detail_a=f"Single HTTP header signal for {b['provider_name']}",
                    detail_b="No independent DNS/ASN/TLS/WAF behavior corroboration",
                    resolution_note="Server/Via header alone can be altered by upstream proxies.",
                )
                rec_conflicts.append(cf_spf)
                all_conflicts.append(cf_spf)

            if rec_conflicts and any(c.conflict_kind == ConflictKind.PROVIDER_CONTRADICTION for c in rec_conflicts):
                band = InfraConfidenceBand.CONFLICTING
            elif all_spoofable or conf < 0.60:
                band = InfraConfidenceBand.WEAK_INDICATION
            elif len(unique_sources) >= 2 and conf >= 0.85:
                band = InfraConfidenceBand.CONFIRMED_MULTI_SOURCE
            elif len(unique_sources) >= 2 or conf >= 0.82:
                band = InfraConfidenceBand.STRONGLY_SUPPORTED
            else:
                band = InfraConfidenceBand.PROBABLE

            cname_out = b["provider_name"]
            cat_out = cat
            is_fp = False
            ov_used: List[InfraOverrideRecord] = []
            if cid in reject_map:
                is_fp = True
                band = InfraConfidenceBand.REJECTED_FALSE_POSITIVE
                ov_used.append(reject_map[cid])
            if pid in provider_override_map:
                ov = provider_override_map[pid]
                ov_used.append(ov)
                if ov.corrected_provider:
                    cname_out = ov.corrected_provider
                if ov.corrected_role:
                    cat_out = ov.corrected_role
                if ov.adjusted_confidence is not None:
                    conf = max(0.0, min(1.0, float(ov.adjusted_confidence)))

            if not is_fp and conf < config.min_confidence_threshold and band != InfraConfidenceBand.CONFLICTING:
                continue

            srcs = sorted({e.evidence_source.value for e in ev_list})
            rules_used = sorted({e.rule_id for e in ev_list})
            expl = (
                f"Correlated {len(ev_list)} signal(s) from {len(unique_sources)} source(s) [{', '.join(srcs[:4])}] "
                f"via [{', '.join(rules_used[:4])}]; origin/edge={oe_state.value}; waf={w_state.value}"
            )
            if rec_conflicts:
                expl += f"; conflicts={len(rec_conflicts)}"

            lim_note = ""
            if w_state == WafDetectionState.CDN_DETECTED_WAF_UNKNOWN:
                lim_note = "CDN presence does NOT prove active WAF enforcement across endpoints."
            elif oe_state == OriginEdgeState.EDGE_STRONGLY_INDICATED:
                lim_note = "Observed address reflects edge delivery infrastructure; origin server remains unknown."

            records.append(
                InfraClassificationRecord(
                    classification_id=cid,
                    session_id=session_id,
                    domain=dom,
                    application=b["app"],
                    provider_id=pid,
                    provider_name=cname_out,
                    product_name=b["waf_product"] or b["proxy_product"] or cname_out,
                    infra_role=cat_out,
                    waf_state=w_state,
                    proxy_state=p_state,
                    origin_edge_state=oe_state,
                    confidence=conf,
                    confidence_band=band,
                    confidence_explanation=expl,
                    observed_ips=sorted(b["ips"]),
                    observed_asns=sorted(b["asns"]),
                    cname_chain=sorted(b["cnames"]),
                    related_tech_ids=sorted(b["tech_ids"]),
                    evidence_records=ev_list,
                    evidence_sources=srcs,
                    matching_rules=rules_used,
                    conflicts=rec_conflicts,
                    has_conflict=bool(rec_conflicts),
                    is_shared_infra=(oe_state in (OriginEdgeState.EDGE_STRONGLY_INDICATED, OriginEdgeState.SHARED_INFRASTRUCTURE)),
                    is_false_positive=is_fp,
                    overrides=ov_used,
                    limitations_note=lim_note,
                    rule_version=ruleset_version,
                )
            )

        return records, all_conflicts
