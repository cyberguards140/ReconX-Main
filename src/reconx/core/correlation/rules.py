"""
ReconX Stage 44 — Modular, Extensible 13-Category Correlation Rule Engine.

Each rule declares complete metadata (ID, category, types, fields, exclusion guards,
version, cost, fixture) and runs deterministically over indexed fact collections
with per-rule error isolation so one failing rule never corrupts unrelated correlations.
"""

from __future__ import annotations

import ipaddress
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlparse

from reconx.core.correlation.confidence import resolve_upstream_origin
from reconx.core.correlation.models import (
    CORRELATION_ENGINE_VERSION,
    CandidateRelationship,
    CorrelationConfig,
    CorrelationFactInput,
    CorrelationRelationshipType as RT,
    CorrelationRuleDefinition,
    EpistemicClass as EC,
    ExternalCorrelationStatus,
    RelationshipDirection as RD,
    RelationshipEvidenceItem,
    RuleCategory as RC,
)
from reconx.core.correlation.security import (
    compute_relationship_id,
    redact_secrets_from_text,
    scrub_payload_secrets,
    stable_hash_hex,
)
from reconx.core.correlation.taxonomy import get_taxonomy_spec

CDN_EDGE_PROVIDERS = frozenset({
    "cloudflare", "fastly", "akamai", "cloudfront", "incapsula", "imperva", "sucuri", "bunnycdn", "vercel_edge"
})

RuleEvaluatorFn = Callable[[List[CorrelationFactInput], CorrelationConfig, str], List[CandidateRelationship]]


def _canon_id(entity_type: str, value: str, workspace_id: str, provided: Optional[str] = None) -> str:
    if provided and provided.strip():
        return provided.strip()
    et = entity_type.strip().lower()
    norm = value.strip().lower()
    if et in {"hostname", "root_domain", "subdomain", "fqdn"}:
        norm = norm.rstrip(".")
    return f"dedup_{et[:10]}_{stable_hash_hex(f'{workspace_id}:{et}:{norm}', 16)}"


def _mk_candidate(
    *,
    ws: str,
    rule: CorrelationRuleDefinition,
    src_cid: str,
    src_type: str,
    src_val: str,
    tgt_cid: str,
    tgt_type: str,
    tgt_val: str,
    rel_type: RT,
    fact: CorrelationFactInput,
    explanation: str,
    epistemic_override: Optional[EC] = None,
    context_key: str = "default",
    extra_attrs: Optional[Dict[str, Any]] = None,
) -> Optional[CandidateRelationship]:
    if not src_cid or not tgt_cid or (src_cid == tgt_cid and src_type == tgt_type):
        return None
    spec = get_taxonomy_spec(rel_type)
    direction = spec.direction if spec else RD.DIRECTED
    epistemic = epistemic_override or fact.directness or (spec.default_epistemic_class if spec else EC.INFERRED)
    rel_id = compute_relationship_id(ws, src_cid, tgt_cid, rel_type.value, direction.value, context_key)
    origin, rel_weight, _ = resolve_upstream_origin(fact.source_tool, fact.source_provider, fact.upstream_origin)
    ev = RelationshipEvidenceItem(
        relationship_id=rel_id,
        workspace_id=ws,
        obs_id=fact.obs_id,
        source_stage=fact.source_stage,
        source_tool=fact.source_tool,
        source_provider=fact.source_provider,
        upstream_origin=origin,
        directness=epistemic,
        reliability=min(1.0, max(0.05, (fact.reliability + rel_weight) / 2.0)),
        evidence_ref=redact_secrets_from_text(fact.evidence_ref),
        evidence_sha256=fact.evidence_sha256,
        summary=redact_secrets_from_text(explanation),
        payload_redacted=scrub_payload_secrets(fact.attributes),
        observed_at=fact.observed_at,
    )
    attrs = scrub_payload_secrets({**(fact.attributes or {}), **(extra_attrs or {})})
    return CandidateRelationship(
        source_canonical_id=src_cid,
        source_entity_type=src_type,
        source_value=redact_secrets_from_text(src_val),
        target_canonical_id=tgt_cid,
        target_entity_type=tgt_type,
        target_value=redact_secrets_from_text(tgt_val),
        relationship_type=rel_type,
        direction=direction,
        context_key=context_key,
        epistemic_class=epistemic,
        rule_id=rule.rule_id,
        rule_version=rule.rule_version,
        explanation=redact_secrets_from_text(explanation),
        ownership_implied=bool(spec.ownership_implied) if spec else False,
        is_tool_ecosystem=bool(spec.is_tool_ecosystem) if spec else False,
        attributes=attrs,
        evidence=ev,
        first_observed_at=fact.observed_at,
        last_observed_at=fact.observed_at,
    )


def _eval_direct_pair(
    facts: List[CorrelationFactInput],
    cfg: CorrelationConfig,
    ws: str,
    rule: CorrelationRuleDefinition,
    *,
    allowed_fact_kinds: Optional[set[str]] = None,
    allowed_rel_types: Optional[set[RT]] = None,
) -> List[CandidateRelationship]:
    out: List[CandidateRelationship] = []
    for f in facts:
        if not f.target_value or not f.target_entity_type:
            continue
        fk = f.fact_kind.strip().lower()
        explicit_rel_str = str(f.attributes.get("relationship_type") or fk).strip().lower()
        matched_rel: Optional[RT] = None
        if allowed_rel_types:
            for rt in allowed_rel_types:
                if explicit_rel_str == rt.value:
                    matched_rel = rt
                    break
        if matched_rel is None:
            if allowed_fact_kinds and fk in allowed_fact_kinds:
                matched_rel = rule.relationship_type
            elif explicit_rel_str == rule.relationship_type.value:
                matched_rel = rule.relationship_type
        if matched_rel is None:
            continue
        # Safety checks:
        # 1. Never attribute origin hosting directly from a CDN edge IP
        prov_l = str(f.attributes.get("provider") or f.target_value or "").strip().lower()
        if cfg.block_cdn_origin_inference and matched_rel in (
            RT.APPLICATION_DEPLOYED_ON_PLATFORM,
            RT.WEB_ORIGIN_HOSTED_BY_PROVIDER,
        ):
            if f.attributes.get("from_cdn_ip_only") or prov_l in CDN_EDGE_PROVIDERS:
                continue
        # 2. Ambiguous single header tech stays capped/flagged
        extra: Dict[str, Any] = {}
        ep = f.directness
        if cfg.penalize_single_header_weak_tech and matched_rel == RT.APPLICATION_USES_TECHNOLOGY:
            if f.attributes.get("single_header_only") or f.attributes.get("ambiguous_fingerprint"):
                extra["weak_single_header"] = True
                ep = EC.UNVERIFIED
        if matched_rel == RT.VERSION_HAS_LIFECYCLE_STATUS:
            extra["non_vulnerability_awareness_only"] = True
        src_cid = _canon_id(f.source_entity_type, f.source_value, ws, f.source_canonical_id)
        tgt_cid = _canon_id(f.target_entity_type, f.target_value, ws, f.target_canonical_id)
        expl = f.attributes.get("explanation") or (
            f"{f.source_entity_type} '{f.source_value}' linked to {f.target_entity_type} '{f.target_value}' "
            f"via {matched_rel.value} from {f.source_tool} ({ep.value})."
        )
        cand = _mk_candidate(
            ws=ws, rule=rule,
            src_cid=src_cid, src_type=f.source_entity_type, src_val=f.source_value,
            tgt_cid=tgt_cid, tgt_type=f.target_entity_type, tgt_val=f.target_value,
            rel_type=matched_rel, fact=f, explanation=str(expl), epistemic_override=ep,
            context_key=str(f.attributes.get("context_key") or f.attributes.get("http_method") or f.attributes.get("rrtype") or "default"),
            extra_attrs=extra,
        )
        if cand:
            out.append(cand)
    return out


def _eval_dns_hierarchy(facts: List[CorrelationFactInput], cfg: CorrelationConfig, ws: str, rule: CorrelationRuleDefinition) -> List[CandidateRelationship]:
    out = _eval_direct_pair(facts, cfg, ws, rule, allowed_fact_kinds={"subdomain", "root_to_subdomain"}, allowed_rel_types={RT.DOMAIN_HAS_SUBDOMAIN})
    seen_roots: Dict[str, Tuple[str, CorrelationFactInput]] = {}
    hosts: List[Tuple[str, str, CorrelationFactInput]] = []
    for f in facts:
        et = f.source_entity_type.lower()
        val = f.source_value.strip().lower().rstrip(".")
        if not val or "." not in val or val.replace(".", "").isdigit():
            continue
        cid = _canon_id(et, val, ws, f.source_canonical_id)
        if et == "root_domain":
            seen_roots[val] = (cid, f)
        elif et in {"subdomain", "hostname", "fqdn"}:
            hosts.append((cid, val, f))
    for h_cid, h_val, f in hosts:
        parts = h_val.split(".")
        for i in range(1, len(parts) - 1):
            cand_root = ".".join(parts[i:])
            if cand_root in seen_roots and cand_root != h_val:
                r_cid, _ = seen_roots[cand_root]
                cand = _mk_candidate(
                    ws=ws, rule=rule,
                    src_cid=r_cid, src_type="root_domain", src_val=cand_root,
                    tgt_cid=h_cid, tgt_type="subdomain", tgt_val=h_val,
                    rel_type=RT.DOMAIN_HAS_SUBDOMAIN, fact=f,
                    epistemic_override=EC.DERIVED,
                    explanation=f"Hostname '{h_val}' deterministically derives subdomain relationship under root domain '{cand_root}'.",
                )
                if cand:
                    out.append(cand)
                break
    return out


def _eval_shared_ip_infra(facts: List[CorrelationFactInput], cfg: CorrelationConfig, ws: str, rule: CorrelationRuleDefinition) -> List[CandidateRelationship]:
    if not cfg.detect_shared_infrastructure:
        return []
    out: List[CandidateRelationship] = []
    by_ip: Dict[str, List[Tuple[str, str, str, CorrelationFactInput]]] = {}
    by_ns: Dict[str, List[Tuple[str, str, str, CorrelationFactInput]]] = {}
    for f in facts:
        rel_s = str(f.attributes.get("relationship_type") or f.fact_kind).lower()
        if not f.target_value:
            continue
        src_cid = _canon_id(f.source_entity_type, f.source_value, ws, f.source_canonical_id)
        tval = f.target_value.strip().lower().rstrip(".")
        if rel_s in ("hostname_resolves_to_ip", "resolves_to", "dns_a", "dns_aaaa"):
            by_ip.setdefault(tval, []).append((src_cid, f.source_entity_type, f.source_value, f))
        elif rel_s in ("domain_uses_nameserver", "domain_has_ns", "dns_ns"):
            by_ns.setdefault(tval, []).append((src_cid, f.source_entity_type, f.source_value, f))

    for shared_ip, entries in by_ip.items():
        uniq = {e[0]: e for e in entries}
        if len(uniq) < 2:
            continue
        ordered = sorted(uniq.values(), key=lambda x: x[2].lower())[:25]
        for idx in range(len(ordered)):
            for jdx in range(idx + 1, min(len(ordered), idx + 8)):
                a, b = ordered[idx], ordered[jdx]
                cand = _mk_candidate(
                    ws=ws, rule=rule,
                    src_cid=a[0], src_type=a[1], src_val=a[2],
                    tgt_cid=b[0], tgt_type=b[1], tgt_val=b[2],
                    rel_type=RT.HOSTNAME_SHARES_IP, fact=a[3],
                    epistemic_override=EC.INFERRED,
                    context_key=f"shared_ip:{shared_ip}",
                    explanation=(
                        f"Hostnames '{a[2]}' and '{b[2]}' were both observed resolving to IP '{shared_ip}'. "
                        f"Note: Shared IP indicates shared network/hosting infrastructure only and does NOT imply common ownership."
                    ),
                    extra_attrs={"shared_ip": shared_ip, "ownership_claimed": False},
                )
                if cand:
                    out.append(cand)

    for shared_ns, entries in by_ns.items():
        uniq = {e[0]: e for e in entries}
        if len(uniq) < 2:
            continue
        ordered = sorted(uniq.values(), key=lambda x: x[2].lower())[:25]
        for idx in range(len(ordered)):
            for jdx in range(idx + 1, min(len(ordered), idx + 8)):
                a, b = ordered[idx], ordered[jdx]
                cand = _mk_candidate(
                    ws=ws, rule=rule,
                    src_cid=a[0], src_type=a[1], src_val=a[2],
                    tgt_cid=b[0], tgt_type=b[1], tgt_val=b[2],
                    rel_type=RT.HOSTNAME_SHARES_NAMESERVER, fact=a[3],
                    epistemic_override=EC.INFERRED,
                    context_key=f"shared_ns:{shared_ns}",
                    explanation=(
                        f"'{a[2]}' and '{b[2]}' share authoritative nameserver '{shared_ns}' "
                        f"(shared DNS infrastructure only; does NOT establish common ownership)."
                    ),
                    extra_attrs={"shared_nameserver": shared_ns, "ownership_claimed": False},
                )
                if cand:
                    out.append(cand)
    return out


def _eval_ip_cidr_match(facts: List[CorrelationFactInput], cfg: CorrelationConfig, ws: str, rule: CorrelationRuleDefinition) -> List[CandidateRelationship]:
    out = _eval_direct_pair(
        facts, cfg, ws, rule,
        allowed_fact_kinds={"ip_in_asn", "ip_in_cidr", "ip_belongs_to_asn", "ip_belongs_to_cidr", "ip_hosting"},
        allowed_rel_types={RT.IP_BELONGS_TO_ASN, RT.IP_BELONGS_TO_CIDR, RT.IP_ASSOCIATED_WITH_HOSTING_PROVIDER, RT.IP_ASSOCIATED_WITH_ASN},
    )
    ips: List[Tuple[str, ipaddress.IPv4Address | ipaddress.IPv6Address, CorrelationFactInput]] = []
    cidrs: List[Tuple[str, ipaddress.IPv4Network | ipaddress.IPv6Network, str]] = []
    for f in facts:
        for cid, et, val in (
            (f.source_canonical_id, f.source_entity_type, f.source_value),
            (f.target_canonical_id, f.target_entity_type, f.target_value),
        ):
            if not et or not val:
                continue
            etl = et.lower()
            if etl in {"ipv4", "ipv6"}:
                try:
                    ips.append((_canon_id(etl, val, ws, cid), ipaddress.ip_address(val.strip()), f))
                except ValueError:
                    pass
            elif etl == "cidr":
                try:
                    cidrs.append((_canon_id("cidr", val, ws, cid), ipaddress.ip_network(val.strip(), strict=False), val.strip()))
                except ValueError:
                    pass
    for ip_cid, ip_obj, f in ips:
        for cidr_cid, net_obj, net_str in cidrs:
            if ip_obj.version == net_obj.version and ip_obj in net_obj:
                cand = _mk_candidate(
                    ws=ws, rule=rule,
                    src_cid=ip_cid, src_type=f"ipv{ip_obj.version}", src_val=str(ip_obj),
                    tgt_cid=cidr_cid, tgt_type="cidr", tgt_val=net_str,
                    rel_type=RT.IP_BELONGS_TO_CIDR, fact=f, epistemic_override=EC.DERIVED,
                    explanation=f"IP '{ip_obj}' deterministically falls inside CIDR prefix '{net_str}'.",
                )
                if cand:
                    out.append(cand)
    return out


def _eval_web_origin_derivation(facts: List[CorrelationFactInput], cfg: CorrelationConfig, ws: str, rule: CorrelationRuleDefinition) -> List[CandidateRelationship]:
    out = _eval_direct_pair(
        facts, cfg, ws, rule,
        allowed_fact_kinds={"serves_origin", "redirect", "hosts_app", "contains_page", "page_resource"},
        allowed_rel_types={
            RT.HOSTNAME_SERVES_WEB_ORIGIN, RT.WEB_ORIGIN_HOSTS_APPLICATION, RT.APPLICATION_CONTAINS_PAGE,
            RT.PAGE_REFERENCES_RESOURCE, RT.PAGE_LOADS_JS_ASSET, RT.URL_REDIRECTS_TO_URL,
        },
    )
    for f in facts:
        if f.source_entity_type.lower() in {"web_origin", "url", "web_page", "api_endpoint"}:
            parsed = urlparse(f.source_value if "://" in f.source_value else f"https://{f.source_value}")
            host = (parsed.hostname or "").strip().lower()
            if host and f.source_entity_type.lower() == "web_origin":
                h_cid = _canon_id("hostname", host, ws)
                o_cid = _canon_id("web_origin", f.source_value, ws, f.source_canonical_id)
                cand = _mk_candidate(
                    ws=ws, rule=rule,
                    src_cid=h_cid, src_type="hostname", src_val=host,
                    tgt_cid=o_cid, tgt_type="web_origin", tgt_val=f.source_value,
                    rel_type=RT.HOSTNAME_SERVES_WEB_ORIGIN, fact=f, epistemic_override=EC.DERIVED,
                    explanation=f"Hostname '{host}' derived from observed web origin '{f.source_value}'.",
                )
                if cand:
                    out.append(cand)
    return out


def _eval_ext_provider_correlation(facts: List[CorrelationFactInput], cfg: CorrelationConfig, ws: str, rule: CorrelationRuleDefinition) -> List[CandidateRelationship]:
    out = _eval_direct_pair(
        facts, cfg, ws, rule,
        allowed_fact_kinds={"external_report", "external_corroboration", "external_conflict", "provider_report"},
        allowed_rel_types={
            RT.ENTITY_REPORTED_BY_PROVIDER, RT.ENTITY_REFERENCED_BY_EXTERNAL_SOURCE,
            RT.PROVIDER_OBS_CORROBORATES_OBS, RT.PROVIDER_OBS_CONFLICTS_WITH_OBS,
            RT.ENTITY_ASSOCIATED_WITH_EXTERNAL_RECORD,
        },
    )
    # Cross-check external provider assertions vs local observations for same source entity + attribute
    local_by_entity: Dict[Tuple[str, str], List[CorrelationFactInput]] = {}
    ext_by_entity: Dict[Tuple[str, str], List[CorrelationFactInput]] = {}
    for f in facts:
        key = (f.source_value.strip().lower(), str(f.attributes.get("attribute_key") or f.target_entity_type or f.fact_kind).lower())
        if f.source_provider or f.source_stage == "stage40":
            ext_by_entity.setdefault(key, []).append(f)
        else:
            local_by_entity.setdefault(key, []).append(f)

    for key, ext_list in ext_by_entity.items():
        loc_list = local_by_entity.get(key, [])
        for ef in ext_list:
            prov_name = ef.source_provider or ef.source_tool or "external_provider"
            if not loc_list:
                status = ExternalCorrelationStatus.MISSING_LOCAL_OBSERVATION.value
                p_cid = _canon_id("provider_identity", prov_name, ws)
                s_cid = _canon_id(ef.source_entity_type, ef.source_value, ws, ef.source_canonical_id)
                cand = _mk_candidate(
                    ws=ws, rule=rule,
                    src_cid=s_cid, src_type=ef.source_entity_type, src_val=ef.source_value,
                    tgt_cid=p_cid, tgt_type="provider_identity", tgt_val=prov_name,
                    rel_type=RT.ENTITY_REPORTED_BY_PROVIDER, fact=ef, epistemic_override=EC.SOURCE_REPORTED,
                    extra_attrs={"external_correlation_status": status},
                    explanation=f"Provider '{prov_name}' reported '{ef.source_value}' ({status}; no local direct observation yet).",
                )
                if cand:
                    out.append(cand)
                continue
            loc = loc_list[0]
            lval = str(loc.target_value or "").strip().lower()
            eval_str = str(ef.target_value or "").strip().lower()
            e_obs_cid = _canon_id("provider_observation", f"{prov_name}:{ef.obs_id}", ws)
            l_obs_cid = _canon_id("scan_observation", f"{loc.source_tool}:{loc.obs_id}", ws)
            if eval_str and lval and eval_str == lval:
                rel = RT.PROVIDER_OBS_CORROBORATES_OBS
                ep = EC.DERIVED
                status = ExternalCorrelationStatus.EXACT_AGREEMENT.value
                expl = f"External provider '{prov_name}' corroborates local observation '{lval}' on '{ef.source_value}'."
            elif eval_str and lval and (eval_str in lval or lval in eval_str):
                rel = RT.PROVIDER_OBS_CORROBORATES_OBS
                ep = EC.DERIVED
                status = ExternalCorrelationStatus.PARTIAL_AGREEMENT.value
                expl = f"External provider '{prov_name}' partially agrees ('{eval_str}') with local observation ('{lval}') on '{ef.source_value}'."
            else:
                rel = RT.PROVIDER_OBS_CONFLICTS_WITH_OBS
                ep = EC.CONFLICTING
                status = ExternalCorrelationStatus.CONTRADICTION.value
                expl = (
                    f"External provider '{prov_name}' reports '{eval_str}' vs local '{loc.source_tool}' observation '{lval}' "
                    f"for '{ef.source_value}'. Local direct observation is preserved."
                )
            cand = _mk_candidate(
                ws=ws, rule=rule,
                src_cid=e_obs_cid, src_type="provider_observation", src_val=f"{prov_name}:{ef.target_value or ef.source_value}",
                tgt_cid=l_obs_cid, tgt_type="scan_observation", tgt_val=f"{loc.source_tool}:{loc.target_value or loc.source_value}",
                rel_type=rel, fact=ef, epistemic_override=ep,
                extra_attrs={"external_correlation_status": status, "local_obs_id": loc.obs_id},
                explanation=expl,
            )
            if cand:
                out.append(cand)
    return out


DEFAULT_CORRELATION_RULES: List[CorrelationRuleDefinition] = [
    CorrelationRuleDefinition(
        rule_id="rule:exact_identity_provider",
        name="Exact Canonical & Provider Identity Linker",
        description="Connects Stage 43 canonical entities directly with reported external/tool provenance identities.",
        category=RC.EXACT_IDENTITY,
        source_types=["root_domain", "subdomain", "hostname", "ipv4", "ipv6", "url", "technology"],
        target_types=["provider_identity", "external_source_record", "provider_observation"],
        relationship_type=RT.ENTITY_REPORTED_BY_PROVIDER,
        required_fields=["source_value", "source_tool"],
        supported_sources=["stage40", "external_intel", "manual"],
        base_confidence=0.80,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:direct_tool_evidence",
        name="Direct Observation & Artifact Provenance",
        description="Links observations to tool execution, provider origin, adapters, capabilities, health checks & artifacts.",
        category=RC.DIRECT_OBSERVATION,
        source_types=["scan_observation", "dns_observation", "network_observation", "tool_identity", "evidence_artifact"],
        target_types=["tool_identity", "provider_identity", "evidence_artifact", "health_check_record", "adapter_identity", "dependency_identity"],
        relationship_type=RT.OBS_PRODUCED_BY_TOOL,
        required_fields=["obs_id", "source_tool"],
        supported_sources=["stage7", "stage42", "tool_health"],
        base_confidence=0.95,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:dns_subdomain_hierarchy",
        name="DNS & Domain Subdomain Hierarchy",
        description="Correlates root domains, subdomains, CNAME aliases, NS/MX/TXT/CAA records and CT certificates.",
        category=RC.DNS_DERIVED,
        source_types=["root_domain", "subdomain", "hostname", "fqdn"],
        target_types=["subdomain", "hostname", "fqdn", "ipv4", "ipv6", "nameserver", "mx_record", "dns_record", "txt_record", "caa_record", "cert_domain_ref"],
        relationship_type=RT.DOMAIN_HAS_SUBDOMAIN,
        required_fields=["source_value", "target_value"],
        supported_sources=["dnsx", "subfinder", "stage22", "stage40", "manual"],
        base_confidence=0.92,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:dns_shared_infrastructure",
        name="Shared IP & Shared Nameserver Detector",
        description="Detects hostnames resolving to the same IP or nameserver while strictly avoiding ownership claims.",
        category=RC.CROSS_SOURCE_CORROBORATION,
        source_types=["root_domain", "subdomain", "hostname", "fqdn"],
        target_types=["root_domain", "subdomain", "hostname", "fqdn"],
        relationship_type=RT.HOSTNAME_SHARES_IP,
        required_fields=["source_value", "target_value"],
        exclusion_conditions=["never_assert_common_ownership"],
        supported_sources=["dnsx", "infra_intel", "stage22", "manual"],
        base_confidence=0.72,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:net_ip_asn_cidr_service",
        name="Network IP, ASN, CIDR & Service Correlator",
        description="Connects IPs to CIDRs, ASNs, hosting providers, open ports, observed services, protocols and certs.",
        category=RC.NETWORK_DERIVED,
        source_types=["ipv4", "ipv6", "port", "network_service"],
        target_types=["asn", "cidr", "hosting_provider", "network_service", "port", "protocol", "product", "cert_domain_ref", "infra_observation"],
        relationship_type=RT.IP_BELONGS_TO_CIDR,
        required_fields=["source_value"],
        supported_sources=["nmap", "naabu", "infra_intel", "stage22", "manual"],
        base_confidence=0.90,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:web_origin_app_redirect",
        name="Web Origin, Application, Page & Redirect Correlator",
        description="Maps hostnames to web origins, applications, pages, resources and redirect observations.",
        category=RC.HTTP_DERIVED,
        source_types=["hostname", "web_origin", "frontend_app", "web_page", "app_page", "url", "vhost"],
        target_types=["web_origin", "frontend_app", "web_page", "app_page", "http_resource", "static_asset", "js_asset", "url", "cdn_provider", "waf_product", "hosting_provider"],
        relationship_type=RT.HOSTNAME_SERVES_WEB_ORIGIN,
        required_fields=["source_value", "target_value"],
        exclusion_conditions=["redirects_do_not_imply_ownership"],
        supported_sources=["httpx", "katana", "crawl", "stage30", "manual"],
        base_confidence=0.88,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:js_asset_callsite_correlator",
        name="JavaScript Asset & Call-Site Relationship Correlator",
        description="Connects pages and frontend apps to JS bundles, source maps, clients, call sites and API refs.",
        category=RC.JAVASCRIPT_DERIVED,
        source_types=["frontend_app", "web_page", "app_page", "js_asset", "script_bundle", "source_map", "frontend_call_site"],
        target_types=["js_asset", "script_bundle", "source_map", "api_endpoint", "graphql_ref", "websocket_endpoint", "frontend_call_site"],
        relationship_type=RT.ASSET_REFERENCES_API_ENDPOINT,
        required_fields=["source_value", "target_value"],
        exclusion_conditions=["never_execute_discovered_endpoints"],
        supported_sources=["js_discovery", "js_endpoints", "stage32", "stage33", "stage37", "manual"],
        base_confidence=0.87,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:api_inventory_schema_params",
        name="API Endpoint, Group, Schema, Param & App-Comm Correlator",
        description="Correlates API endpoints across groups, Stage 35 OpenAPI specs, Stage 36 parameters & Stage 37 comms.",
        category=RC.API_DERIVED,
        source_types=["api_endpoint", "api_operation", "api_group", "frontend_app", "web_origin"],
        target_types=["api_group", "api_schema", "api_operation", "parameter_def", "query_param", "protocol", "frontend_app", "web_origin", "hostname"],
        relationship_type=RT.ENDPOINT_DOCUMENTED_BY_SCHEMA,
        required_fields=["source_value", "target_value"],
        supported_sources=["api_intel", "api_schema", "api_parameters", "app_communication", "manual"],
        base_confidence=0.90,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:tech_product_vendor_lifecycle",
        name="Technology, Product, Vendor, Version & Lifecycle Correlator",
        description="Connects apps and origins to detected technologies, vendors, versions & Stage 41 support status.",
        category=RC.TECHNOLOGY_DERIVED,
        source_types=["frontend_app", "web_origin", "hostname", "technology", "product", "software_version"],
        target_types=["technology", "product", "vendor", "software_version", "lifecycle_record", "evidence_artifact", "hosting_provider", "cdn_provider"],
        relationship_type=RT.APPLICATION_USES_TECHNOLOGY,
        required_fields=["source_value", "target_value"],
        exclusion_conditions=["cap_ambiguous_single_header", "never_infer_vulnerability_from_eol"],
        supported_sources=["tech_intel", "tech_lifecycle", "httpx", "manual"],
        base_confidence=0.84,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:infra_cdn_waf_proxy_hosting",
        name="CDN, WAF, Reverse Proxy & Edge Infrastructure Correlator",
        description="Maps domains, origins, IPs and services to CDN/WAF/reverse-proxy/hosting evidence safely.",
        category=RC.INFRASTRUCTURE_DERIVED,
        source_types=["root_domain", "subdomain", "hostname", "web_origin", "ipv4", "ipv6", "network_service", "infra_observation"],
        target_types=["cdn_provider", "waf_product", "reverse_proxy", "hosting_provider", "asn", "infra_observation"],
        relationship_type=RT.DOMAIN_USES_CDN,
        required_fields=["source_value", "target_value"],
        exclusion_conditions=["cdn_ip_never_infers_origin_platform"],
        supported_sources=["infra_intel", "dnsx", "httpx", "manual"],
        base_confidence=0.86,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:ext_provider_corroboration",
        name="External Intelligence vs Local Corroborator",
        description="Compares external provider outputs against local observations, preserving source attribution and disagreements.",
        category=RC.EXTERNAL_PROVIDER,
        source_types=["root_domain", "subdomain", "hostname", "ipv4", "ipv6", "url", "provider_observation"],
        target_types=["provider_identity", "external_source_record", "scan_observation", "dns_observation", "network_observation"],
        relationship_type=RT.PROVIDER_OBS_CORROBORATES_OBS,
        required_fields=["source_value"],
        exclusion_conditions=["external_never_overrides_stronger_local_silently"],
        supported_sources=["external_intel", "stage40", "shodan", "crtsh", "virustotal", "manual"],
        base_confidence=0.78,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:historical_temporal_evaluator",
        name="Temporal & Historical Relationship Comparator",
        description="Maintains historical relationship states cleanly without deleting single-scan missing observations.",
        category=RC.HISTORICAL,
        source_types=["relationship_record", "historical_record"],
        target_types=["relationship_record", "historical_record"],
        relationship_type=RT.EVIDENCE_SUPPORTS_RELATIONSHIP,
        required_fields=["obs_id"],
        supported_sources=["correlation_history", "stage22", "manual"],
        base_confidence=0.90,
    ),
    CorrelationRuleDefinition(
        rule_id="rule:conflict_and_inconsistency_guard",
        name="Cross-Source Inconsistency & Conflict Marker",
        description="Evaluates conflicting attributes across local and external sources without hiding opposing facts.",
        category=RC.CONFLICT_DETECTION,
        source_types=["root_domain", "subdomain", "hostname", "ipv4", "web_origin", "api_endpoint", "technology", "provider_observation"],
        target_types=["ipv4", "ipv6", "dns_record", "technology", "software_version", "hosting_provider", "scan_observation"],
        relationship_type=RT.PROVIDER_OBS_CONFLICTS_WITH_OBS,
        required_fields=["obs_id"],
        supported_sources=["correlation_conflicts", "stage36", "stage38", "stage39", "stage40", "manual"],
        base_confidence=0.85,
    ),
]


_BUILTIN_EVALUATORS: Dict[str, RuleEvaluatorFn] = {}


class CorrelationRuleRegistry:
    """Extensible registry of documented correlation rules and their deterministic evaluators."""

    def __init__(self) -> None:
        self._rules: Dict[str, CorrelationRuleDefinition] = {r.rule_id: r for r in DEFAULT_CORRELATION_RULES}
        self._evaluators: Dict[str, RuleEvaluatorFn] = {}
        self._register_builtin_evaluators()

    def _register_builtin_evaluators(self) -> None:
        r_map = self._rules
        self._evaluators["rule:exact_identity_provider"] = lambda facts, cfg, ws: _eval_direct_pair(
            facts, cfg, ws, r_map["rule:exact_identity_provider"],
            allowed_fact_kinds={"external_source", "reported_by"},
            allowed_rel_types={RT.ENTITY_REPORTED_BY_PROVIDER, RT.ENTITY_REFERENCED_BY_EXTERNAL_SOURCE, RT.ENTITY_ASSOCIATED_WITH_EXTERNAL_RECORD},
        )
        self._evaluators["rule:direct_tool_evidence"] = lambda facts, cfg, ws: _eval_direct_pair(
            facts, cfg, ws, r_map["rule:direct_tool_evidence"],
            allowed_fact_kinds={"tool_health", "tool_evidence", "evidence_artifact"},
            allowed_rel_types={
                RT.OBS_PRODUCED_BY_TOOL, RT.OBS_RETURNED_BY_PROVIDER, RT.OBS_SUPPORTED_BY_EVIDENCE_ARTIFACT,
                RT.TOOL_IMPLEMENTS_CAPABILITY, RT.TOOL_USES_ADAPTER, RT.TOOL_HAS_HEALTH_OBSERVATION, RT.EVIDENCE_SUPPORTS_RELATIONSHIP,
            },
        )
        self._evaluators["rule:dns_subdomain_hierarchy"] = lambda facts, cfg, ws: _eval_dns_hierarchy(
            facts, cfg, ws, r_map["rule:dns_subdomain_hierarchy"]
        ) + _eval_direct_pair(
            facts, cfg, ws, r_map["rule:dns_subdomain_hierarchy"],
            allowed_fact_kinds={"dns_resolve", "resolves_to", "cname", "ns", "mx", "dns_record", "cert_domain", "external_hostname"},
            allowed_rel_types={
                RT.HOSTNAME_RESOLVES_TO_IP, RT.HOSTNAME_ALIASES_CNAME, RT.DOMAIN_USES_NAMESERVER,
                RT.DOMAIN_USES_MAIL_EXCHANGER, RT.DOMAIN_PUBLISHES_DNS_RECORD,
                RT.DOMAIN_ASSOCIATED_WITH_CERTIFICATE, RT.DOMAIN_REFERENCES_EXTERNAL_HOSTNAME,
            },
        )
        self._evaluators["rule:dns_shared_infrastructure"] = lambda facts, cfg, ws: _eval_shared_ip_infra(
            facts, cfg, ws, r_map["rule:dns_shared_infrastructure"]
        )
        self._evaluators["rule:net_ip_asn_cidr_service"] = lambda facts, cfg, ws: _eval_ip_cidr_match(
            facts, cfg, ws, r_map["rule:net_ip_asn_cidr_service"]
        ) + _eval_direct_pair(
            facts, cfg, ws, r_map["rule:net_ip_asn_cidr_service"],
            allowed_fact_kinds={"service", "port_service", "tls_cert", "infra_obs"},
            allowed_rel_types={
                RT.IP_EXPOSES_OBSERVED_SERVICE, RT.PORT_RUNS_SERVICE, RT.SERVICE_USES_PROTOCOL,
                RT.SERVICE_IDENTIFIED_AS_PRODUCT, RT.SERVICE_ASSOCIATED_WITH_CERTIFICATE, RT.IP_ASSOCIATED_WITH_INFRA_OBSERVATION,
            },
        )
        self._evaluators["rule:web_origin_app_redirect"] = lambda facts, cfg, ws: _eval_web_origin_derivation(
            facts, cfg, ws, r_map["rule:web_origin_app_redirect"]
        )
        self._evaluators["rule:js_asset_callsite_correlator"] = lambda facts, cfg, ws: _eval_direct_pair(
            facts, cfg, ws, r_map["rule:js_asset_callsite_correlator"],
            allowed_fact_kinds={"js_asset", "js_endpoint", "api_client", "call_site"},
            allowed_rel_types={
                RT.APPLICATION_USES_FRONTEND_ASSET, RT.ASSET_REFERENCES_API_ENDPOINT,
                RT.ASSET_CONTAINS_API_CLIENT, RT.FRONTEND_CALL_SITE_REFERENCES_ENDPOINT,
                RT.PAGE_LOADS_JS_ASSET,
            },
        )
        self._evaluators["rule:api_inventory_schema_params"] = lambda facts, cfg, ws: _eval_direct_pair(
            facts, cfg, ws, r_map["rule:api_inventory_schema_params"],
            allowed_fact_kinds={"api_group", "api_schema", "api_param", "app_comm", "page_api"},
            allowed_rel_types={
                RT.ENDPOINT_BELONGS_TO_API_GROUP, RT.ENDPOINT_DOCUMENTED_BY_SCHEMA,
                RT.ENDPOINT_EXPOSES_PARAMETER, RT.ENDPOINT_COMMUNICATES_THROUGH_PROTOCOL,
                RT.API_GROUP_ASSOCIATED_WITH_APPLICATION, RT.FRONTEND_APP_COMMUNICATES_WITH_BACKEND,
                RT.PAGE_REFERENCES_API_ENDPOINT,
            },
        )
        self._evaluators["rule:tech_product_vendor_lifecycle"] = lambda facts, cfg, ws: _eval_direct_pair(
            facts, cfg, ws, r_map["rule:tech_product_vendor_lifecycle"],
            allowed_fact_kinds={"tech", "product", "vendor", "version", "lifecycle", "framework", "tech_evidence"},
            allowed_rel_types={
                RT.APPLICATION_USES_TECHNOLOGY, RT.TECHNOLOGY_HAS_PRODUCT_IDENTITY,
                RT.PRODUCT_BELONGS_TO_VENDOR, RT.PRODUCT_HAS_DETECTED_VERSION,
                RT.VERSION_HAS_LIFECYCLE_STATUS, RT.APPLICATION_USES_FRAMEWORK,
                RT.WEB_ORIGIN_EXPOSES_TECHNOLOGY_EVIDENCE, RT.TECHNOLOGY_ASSOCIATED_WITH_HOSTING_INFRA,
            },
        )
        self._evaluators["rule:infra_cdn_waf_proxy_hosting"] = lambda facts, cfg, ws: _eval_direct_pair(
            facts, cfg, ws, r_map["rule:infra_cdn_waf_proxy_hosting"],
            allowed_fact_kinds={"cdn", "waf", "reverse_proxy", "hosting", "platform", "shared_infra", "edge"},
            allowed_rel_types={
                RT.DOMAIN_USES_CDN, RT.WEB_ORIGIN_USES_CDN, RT.DOMAIN_USES_REVERSE_PROXY,
                RT.WEB_ORIGIN_PROTECTED_BY_WAF, RT.WEB_ORIGIN_HOSTED_BY_PROVIDER,
                RT.WEB_ORIGIN_ASSOCIATED_WITH_HOSTING_PROVIDER, RT.SERVICE_ASSOCIATED_WITH_INFRASTRUCTURE,
                RT.HOSTNAME_SHARES_INFRASTRUCTURE, RT.APPLICATION_DEPLOYED_ON_PLATFORM,
                RT.ORIGIN_OBSERVATION_ASSOCIATED_WITH_EDGE,
            },
        )
        self._evaluators["rule:ext_provider_corroboration"] = lambda facts, cfg, ws: _eval_ext_provider_correlation(
            facts, cfg, ws, r_map["rule:ext_provider_corroboration"]
        )

    def register_rule(self, rule: CorrelationRuleDefinition, evaluator: Optional[RuleEvaluatorFn] = None) -> None:
        self._rules[rule.rule_id] = rule
        if evaluator is not None:
            self._evaluators[rule.rule_id] = evaluator
        else:
            self._evaluators[rule.rule_id] = lambda facts, cfg, ws, _r=rule: _eval_direct_pair(facts, cfg, ws, _r)

    def list_rules(self) -> List[CorrelationRuleDefinition]:
        return list(self._rules.values())

    def get_rule(self, rule_id: str) -> Optional[CorrelationRuleDefinition]:
        return self._rules.get(rule_id)

    def set_rule_enabled(self, rule_id: str, enabled: bool) -> bool:
        if rule_id not in self._rules:
            return False
        self._rules[rule_id].enabled = bool(enabled)
        return True

    def rule_matches_config(self, rule: CorrelationRuleDefinition, cfg: CorrelationConfig) -> bool:
        if not rule.enabled:
            return False
        if cfg.enabled_rules.strip():
            selected = {x.strip() for x in cfg.enabled_rules.split(",") if x.strip()}
            if rule.rule_id not in selected:
                return False
        rg = cfg.rule_groups.strip().lower()
        cat_to_group = {
            RC.DNS_DERIVED: "dns_domain",
            RC.NETWORK_DERIVED: "network",
            RC.HTTP_DERIVED: "web",
            RC.JAVASCRIPT_DERIVED: "js_api",
            RC.API_DERIVED: "js_api",
            RC.TECHNOLOGY_DERIVED: "technology",
            RC.INFRASTRUCTURE_DERIVED: "infrastructure",
            RC.EXTERNAL_PROVIDER: "external_intel",
            RC.DIRECT_OBSERVATION: "tool_evidence",
            RC.EXACT_IDENTITY: "external_intel",
            RC.CROSS_SOURCE_CORROBORATION: "dns_domain",
            RC.HISTORICAL: "all",
            RC.CONFLICT_DETECTION: "all",
        }
        grp_name = cat_to_group.get(rule.category, "all")
        if rg and rg != "all":
            allowed_grps = {x.strip() for x in rg.split(",") if x.strip()}
            if grp_name != "all" and grp_name not in allowed_grps and rule.category.value not in allowed_grps:
                return False
        if not cfg.include_dns_domain_rules and rule.category == RC.DNS_DERIVED:
            return False
        if not cfg.include_network_rules and rule.category == RC.NETWORK_DERIVED:
            return False
        if not cfg.include_web_http_rules and rule.category == RC.HTTP_DERIVED:
            return False
        if not cfg.include_js_api_rules and rule.category in (RC.JAVASCRIPT_DERIVED, RC.API_DERIVED):
            return False
        if not cfg.include_tech_lifecycle_rules and rule.category == RC.TECHNOLOGY_DERIVED:
            return False
        if not cfg.include_infra_rules and rule.category == RC.INFRASTRUCTURE_DERIVED:
            return False
        if not cfg.include_external_provider_rules and rule.category in (RC.EXTERNAL_PROVIDER, RC.EXACT_IDENTITY):
            return False
        if not cfg.include_tool_evidence_rules and rule.category == RC.DIRECT_OBSERVATION:
            return False
        return True

    def evaluate_rule(
        self,
        rule_id: str,
        facts: List[CorrelationFactInput],
        cfg: CorrelationConfig,
        ws: str,
    ) -> List[CandidateRelationship]:
        rule = self._rules.get(rule_id)
        fn = self._evaluators.get(rule_id)
        if not rule or not fn:
            return []
        return fn(facts, cfg, ws)
