"""
ReconX Stage 39 — Passive Multi-Stage Infrastructure Evidence Collector & Bounded Opt-In Validator.

Collects and reuses existing evidence cleanly from:
- Stages 12-13: DNS records (A, AAAA, CNAME chains, NS, MX, TXT, TTLs)
- Stage 14: IP, ASN, CIDR, RDAP & `NetworkOrganizationResolver` (`provider_resolver`)
- Stage 15: `cloud_dataset_manager.match_ip` (longest-prefix curated CDN/Cloud CIDRs) & `pattern_matcher`
- Stages 17 & 21: `CertificateDossier` & `TLSObservation` (Issuer, Subject, SANs, ALPN, TLS version)
- Stages 19 & 20: `ServiceObservation` & `ServiceVersionObservation`
- Stage 24: `HttpResponseObservation` headers, cookies (names only), cache headers, redirects & WAF signals
- Stage 31 & 38: `CdnHostingCorrelator` & `tech_intel_service` (zero duplication of Stage 38 tech records)
- Optional bounded active validation: STRICTLY opt-in, authorized public targets only, GET/HEAD-only,
  no WAF bypass payloads, no private/loopback/link-local/metadata IPs.
"""

from __future__ import annotations

import ipaddress
import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from reconx.core.certificates.models import CertificateDossier
from reconx.core.cloud.datasets import cloud_dataset_manager
from reconx.core.cloud.patterns import pattern_matcher
from reconx.core.dns.models import DNSDossier
from reconx.core.http.models import HttpResponseObservation
from reconx.core.infra_intel.models import (
    AsnIpAssociationRecord,
    DnsCnameChainRecord,
    InfraCategory,
    InfraEvidenceRecord,
    InfraEvidenceSource,
    InfraIntelConfig,
    InfraMatchingMethod,
    OriginEdgeState,
    TlsCorrelationRecord,
)
from reconx.core.infra_intel.rules import InfraRuleCatalogue, infra_rule_catalogue
from reconx.core.infra_intel.security import (
    bounded_cname_trace,
    hosts_match_boundary,
    is_public_safe_host_or_ip,
    normalize_ip_address,
    redact_excerpt,
    sanitize_domain,
    sanitize_header_pair,
    sanitize_source_location,
    validate_safe_validation_url,
)
from reconx.core.network.models import IPNetworkDossier
from reconx.core.network.provider import provider_resolver
from reconx.core.services.models import ServiceObservation
from reconx.core.tech_intel.service import tech_intel_service
from reconx.core.tls.models import TLSObservation
from reconx.core.versions.models import ServiceVersionObservation


_WAF_STATUS_RE = re.compile(r"(cloudflare|incapsula|aws\s*waf|fortiweb|mod_security|sucuri|reference\s*#|request\s+blocked)", re.IGNORECASE)

_PROVIDER_ALIAS_NORM: Dict[str, Tuple[str, str, InfraCategory]] = {
    "cloudflare": ("cloudflare_cdn", "Cloudflare CDN", InfraCategory.CDN),
    "fastly": ("fastly_cdn", "Fastly", InfraCategory.CDN),
    "akamai": ("akamai_cdn", "Akamai CDN", InfraCategory.CDN),
    "cloudfront": ("amazon_cloudfront", "Amazon CloudFront", InfraCategory.CDN),
    "amazon cloudfront": ("amazon_cloudfront", "Amazon CloudFront", InfraCategory.CDN),
    "aws": ("aws", "Amazon Web Services", InfraCategory.CLOUD_PROVIDER),
    "amazon": ("aws", "Amazon Web Services", InfraCategory.CLOUD_PROVIDER),
    "azure": ("azure", "Microsoft Azure", InfraCategory.CLOUD_PROVIDER),
    "gcp": ("gcp", "Google Cloud Platform", InfraCategory.CLOUD_PROVIDER),
    "google": ("gcp", "Google Cloud Platform", InfraCategory.CLOUD_PROVIDER),
    "oracle": ("oracle_cloud", "Oracle Cloud Infrastructure", InfraCategory.CLOUD_PROVIDER),
    "digitalocean": ("digitalocean", "DigitalOcean", InfraCategory.HOSTING_PROVIDER),
    "hetzner": ("hetzner", "Hetzner Online", InfraCategory.HOSTING_PROVIDER),
    "ovh": ("ovhcloud", "OVHcloud", InfraCategory.HOSTING_PROVIDER),
    "ovhcloud": ("ovhcloud", "OVHcloud", InfraCategory.HOSTING_PROVIDER),
    "vultr": ("vultr", "Vultr", InfraCategory.HOSTING_PROVIDER),
    "linode": ("linode_akamai", "Linode / Akamai Cloud", InfraCategory.HOSTING_PROVIDER),
    "scaleway": ("scaleway", "Scaleway", InfraCategory.HOSTING_PROVIDER),
    "vercel": ("vercel", "Vercel", InfraCategory.MANAGED_PLATFORM),
    "netlify": ("netlify", "Netlify", InfraCategory.MANAGED_PLATFORM),
    "github_pages": ("github_pages", "GitHub Pages", InfraCategory.MANAGED_PLATFORM),
    "fly_io": ("fly_io", "Fly.io", InfraCategory.MANAGED_PLATFORM),
    "render": ("render", "Render", InfraCategory.MANAGED_PLATFORM),
    "envoy": ("envoy", "Envoy Proxy", InfraCategory.REVERSE_PROXY),
    "haproxy": ("haproxy", "HAProxy", InfraCategory.REVERSE_PROXY),
    "traefik": ("traefik", "Traefik Proxy", InfraCategory.REVERSE_PROXY),
    "varnish cache": ("varnish", "Varnish Cache", InfraCategory.REVERSE_PROXY),
    "varnish": ("varnish", "Varnish Cache", InfraCategory.REVERSE_PROXY),
    "caddy": ("caddy", "Caddy Proxy", InfraCategory.REVERSE_PROXY),
    "nginx": ("nginx_proxy", "Nginx Reverse Proxy", InfraCategory.REVERSE_PROXY),
    "openresty": ("openresty", "OpenResty", InfraCategory.REVERSE_PROXY),
}

# Tuple: (domain, application, provider_id, provider_name, category, waf_product, proxy_product, evidence, extra_ips, extra_asns, cnames, related_tech_ids, origin_hint)
InfraRawSignal = Tuple[
    str,
    str,
    str,
    str,
    InfraCategory,
    Optional[str],
    Optional[str],
    InfraEvidenceRecord,
    List[str],
    List[int],
    List[str],
    List[str],
    Optional[OriginEdgeState],
]


def _cat_enabled(cat: InfraCategory, cfg: InfraIntelConfig) -> bool:
    mp = {
        InfraCategory.CDN: cfg.enable_cdn_identification,
        InfraCategory.WAF: cfg.enable_waf_identification,
        InfraCategory.REVERSE_PROXY: cfg.enable_reverse_proxy_identification,
        InfraCategory.HOSTING_PROVIDER: cfg.enable_hosting_identification,
        InfraCategory.CLOUD_PROVIDER: cfg.enable_cloud_provider_identification,
        InfraCategory.MANAGED_PLATFORM: cfg.enable_hosting_identification,
        InfraCategory.LOAD_BALANCER: cfg.enable_load_balancer_identification,
        InfraCategory.DNS_PROVIDER: cfg.enable_dns_classification,
        InfraCategory.AS_OPERATOR: cfg.enable_asn_classification,
        InfraCategory.EDGE_NETWORK: cfg.enable_cdn_identification,
    }
    return mp.get(cat, True) is not False


class InfraEvidenceIngestor:
    """Collects passive Stage 12-38 infrastructure intelligence plus strictly bounded opt-in validation."""

    def __init__(self, catalogue: Optional[InfraRuleCatalogue] = None) -> None:
        self.rules = catalogue or infra_rule_catalogue

    def collect_all(
        self,
        *,
        target: str,
        session_id: str,
        config: InfraIntelConfig,
        dns_dossiers: Optional[List[DNSDossier]] = None,
        raw_dns_records: Optional[List[Dict[str, Any]]] = None,
        network_dossiers: Optional[List[IPNetworkDossier]] = None,
        raw_ip_asn_records: Optional[List[Dict[str, Any]]] = None,
        http_observations: Optional[List[HttpResponseObservation]] = None,
        raw_http_responses: Optional[List[Dict[str, Any]]] = None,
        certificate_dossiers: Optional[List[CertificateDossier]] = None,
        tls_observations: Optional[List[TLSObservation]] = None,
        service_observations: Optional[List[ServiceObservation]] = None,
        version_observations: Optional[List[ServiceVersionObservation]] = None,
        stage38_session_id: Optional[str] = None,
        known_origin_ips: Optional[List[str]] = None,
        validation_fetcher: Optional[Callable[[str, str, float, int], Dict[str, Any]]] = None,
        is_cancelled: Optional[Callable[[], bool]] = None,
    ) -> Tuple[
        List[InfraRawSignal],
        List[DnsCnameChainRecord],
        List[AsnIpAssociationRecord],
        List[TlsCorrelationRecord],
        List[str],
    ]:
        _cancelled = is_cancelled or (lambda: False)
        signals: List[InfraRawSignal] = []
        dns_chains: List[DnsCnameChainRecord] = []
        asn_ips: List[AsnIpAssociationRecord] = []
        tls_corrs: List[TlsCorrelationRecord] = []
        warnings: List[str] = []

        seed_dom = sanitize_domain(target)
        wildcard = target.strip() in ("*", "all", "default")
        origin_ip_set = {normalize_ip_address(ip)[0] for ip in (known_origin_ips or []) if ip}
        max_ev = max(10, config.max_evidence_records)

        def emit(
            domain: str,
            provider_id: str,
            provider_name: str,
            category: InfraCategory,
            *,
            rule_id: str,
            rule_ver: str,
            source_stage: str,
            evidence_source: InfraEvidenceSource,
            matching_method: InfraMatchingMethod,
            source_location: str,
            matched_pattern: str,
            raw_excerpt: Optional[str] = None,
            weight: float = 0.80,
            spoofable: bool = False,
            waf_product: Optional[str] = None,
            proxy_product: Optional[str] = None,
            application: Optional[str] = None,
            ips: Optional[List[str]] = None,
            asns: Optional[List[int]] = None,
            cnames: Optional[List[str]] = None,
            tech_ids: Optional[List[str]] = None,
            origin_hint: Optional[OriginEdgeState] = None,
        ) -> None:
            if len(signals) >= max_ev or not _cat_enabled(category, config):
                return
            dom = sanitize_domain(domain or seed_dom)
            ev = InfraEvidenceRecord(
                session_id=session_id,
                rule_id=rule_id,
                rule_version=rule_ver,
                source_stage=source_stage,
                evidence_source=evidence_source,
                matching_method=matching_method,
                source_location=sanitize_source_location(source_location) or dom,
                matched_pattern=redact_excerpt(matched_pattern, max_len=160),
                raw_excerpt_redacted=redact_excerpt(raw_excerpt, max_len=240) if raw_excerpt else None,
                confidence_contribution=max(0.05, min(0.99, float(weight))),
                is_spoofable=spoofable,
            )
            signals.append(
                (
                    dom,
                    application or f"https://{dom}",
                    provider_id,
                    provider_name,
                    category,
                    waf_product,
                    proxy_product,
                    ev,
                    list(ips or []),
                    list(asns or []),
                    list(cnames or []),
                    list(tech_ids or []),
                    origin_hint,
                )
            )

        def _process_ip_record(
            dom: str,
            raw_ip: str,
            asn: Optional[int],
            as_org: Optional[str],
            cidr: Optional[str],
            rdap_org: Optional[str],
            region: Optional[str],
            source_stage: str,
            is_anycast_hint: bool = False,
        ) -> None:
            try:
                cip, ipver, scope = normalize_ip_address(raw_ip)
            except ValueError:
                return

            ds_provider: Optional[str] = None
            ds_service: Optional[str] = None
            ds_cidr = cidr
            if config.enable_cloud_dataset_matching is not False and scope == "PUBLIC":
                match = cloud_dataset_manager.match_ip(cip)
                if match:
                    ds_provider = match.provider_id
                    ds_service = match.service
                    ds_cidr = ds_cidr or match.cidr

            # Classify conservative origin-versus-edge state
            edge_providers = {"cloudflare", "fastly", "akamai", "cloudfront", "azure_frontdoor", "imperva"}
            prov_tag = (ds_provider or "").lower()
            org_lower = f"{as_org or ''} {rdap_org or ''}".lower()

            if cip in origin_ip_set:
                oe_state = OriginEdgeState.ORIGIN_EXPLICITLY_KNOWN
            elif (
                prov_tag in ("cloudflare", "fastly")
                or (ds_service and any(tok in ds_service.upper() for tok in ("CDN", "CLOUDFRONT", "FRONTDOOR", "EDGE")))
                or any(k in org_lower for k in ("cloudflare", "fastly", "akamai", "imperva"))
            ):
                oe_state = OriginEdgeState.EDGE_STRONGLY_INDICATED
            elif prov_tag in ("aws", "gcp", "azure", "digitalocean", "github_pages") or any(k in org_lower for k in ("amazon", "google", "microsoft", "hetzner", "digitalocean", "ovh", "linode", "vultr", "oracle", "scaleway")):
                oe_state = OriginEdgeState.HOSTING_INDICATED
            else:
                oe_state = OriginEdgeState.ORIGIN_UNKNOWN

            asn_ips.append(
                AsnIpAssociationRecord(
                    session_id=session_id,
                    domain=dom,
                    ip_address=cip,
                    ip_version=ipver,
                    ip_scope=scope,
                    asn=asn,
                    as_org=as_org,
                    cidr=ds_cidr,
                    rdap_org=rdap_org,
                    cloud_dataset_provider=ds_provider,
                    cloud_dataset_service=ds_service,
                    region=region,
                    origin_edge_state=oe_state,
                    is_anycast=is_anycast_hint or ("cloudflare" in org_lower or "fastly" in org_lower),
                )
            )

            # Emit official Stage 15 CIDR dataset attribution
            if ds_provider:
                norm_p = _PROVIDER_ALIAS_NORM.get(ds_provider, (ds_provider, ds_provider.upper(), InfraCategory.CLOUD_PROVIDER))
                pid, pname, pcat = norm_p
                if ds_service and "CLOUDFRONT" in ds_service.upper():
                    pid, pname, pcat = ("amazon_cloudfront", "Amazon CloudFront", InfraCategory.CDN)
                    oe_state = OriginEdgeState.EDGE_STRONGLY_INDICATED
                emit(
                    dom,
                    pid,
                    pname,
                    pcat,
                    rule_id=f"stage15.cidr.{pid}",
                    rule_ver="1.0.0",
                    source_stage=source_stage,
                    evidence_source=InfraEvidenceSource.IP_DATASET_CIDR,
                    matching_method=InfraMatchingMethod.CIDR_LONGEST_PREFIX,
                    source_location=f"{dom} -> {cip}",
                    matched_pattern=f"{cip} in {ds_cidr} ({ds_service or pid})",
                    weight=0.95 * config.asn_evidence_weight,
                    ips=[cip],
                    asns=[asn] if asn else [],
                    origin_hint=oe_state,
                )

            # Emit Stage 14 ASN/RDAP operator attribution cleanly separated
            if (asn or as_org or rdap_org) and config.enable_asn_classification is not False:
                from reconx.core.network.models import ASNInfo, RDAPNetworkInfo

                ainfo = ASNInfo(asn=asn or 0, org_name=as_org or "", as_name=as_org or "") if (asn or as_org) else None
                rinfo = (
                    RDAPNetworkInfo(
                        handle="RDAP",
                        name=rdap_org,
                        start_address=cip,
                        end_address=cip,
                        org_name=rdap_org,
                    )
                    if rdap_org
                    else None
                )
                prov_info = provider_resolver.resolve_provider(ainfo, rinfo)
                low_org = prov_info.provider_name.lower()
                matched_alias = None
                for k, v in _PROVIDER_ALIAS_NORM.items():
                    if k in low_org:
                        matched_alias = v
                        break
                if matched_alias:
                    mpid, mpname, mpcat = matched_alias
                else:
                    slug = re.sub(r"[^a-z0-9_]+", "_", low_org).strip("_") or f"as{asn or 0}"
                    mpid = f"asn_{slug}"
                    mpname = prov_info.provider_name
                    mpcat = InfraCategory.HOSTING_PROVIDER if "HOSTING" in prov_info.provider_type.value else InfraCategory.AS_OPERATOR
                emit(
                    dom,
                    mpid,
                    mpname,
                    mpcat,
                    rule_id=f"stage14.asn.{mpid}",
                    rule_ver="1.0.0",
                    source_stage=source_stage,
                    evidence_source=InfraEvidenceSource.ASN_REGISTRY,
                    matching_method=InfraMatchingMethod.ASN_LOOKUP,
                    source_location=f"{dom} -> {cip} (AS{asn or '?'})",
                    matched_pattern=f"AS{asn or '?'} {as_org or rdap_org or ''}".strip(),
                    weight=0.88 * config.asn_evidence_weight,
                    ips=[cip],
                    asns=[asn] if asn else [],
                    origin_hint=oe_state,
                )

        # === 1. DNS Intelligence (Stages 12-13 Dossiers + Raw DNS) ===
        if config.enable_dns_classification is not False:
            dns_inputs: List[Dict[str, Any]] = []
            for ddos in (dns_dossiers or [])[: config.max_domains_processed]:
                a_recs = [r.record_value for r in ddos.records_by_type.get("A", [])]
                aaaa_recs = [r.record_value for r in ddos.records_by_type.get("AAAA", [])]
                ns_recs = [r.record_value for r in ddos.records_by_type.get("NS", [])]
                mx_recs = [r.record_value for r in ddos.records_by_type.get("MX", [])]
                txt_recs = [r.record_value for r in ddos.records_by_type.get("TXT", [])]
                ttls = [r.ttl for recs in ddos.records_by_type.values() for r in recs if r.ttl is not None]
                chain_links = (
                    [{"source": l.source, "target": l.target, "ttl": l.ttl} for l in ddos.cname_chain.chain]
                    if ddos.cname_chain
                    else [
                        {"source": r.normalized_domain, "target": r.record_value, "ttl": r.ttl}
                        for r in ddos.records_by_type.get("CNAME", [])
                    ]
                )
                dns_inputs.append(
                    {
                        "domain": ddos.target,
                        "a": a_recs,
                        "aaaa": aaaa_recs,
                        "ns": ns_recs,
                        "mx": mx_recs,
                        "txt": txt_recs,
                        "cnames": chain_links,
                        "min_ttl": min(ttls) if ttls else None,
                        "stage": "stage12",
                    }
                )
            for row in (raw_dns_records or [])[: config.max_domains_processed]:
                dns_inputs.append({**row, "stage": str(row.get("stage") or "dns_input")})

            for item in dns_inputs:
                if _cancelled():
                    break
                dom = sanitize_domain(str(item.get("domain") or seed_dom))
                a_list = [str(x) for x in (item.get("a") or [])][:100]
                aaaa_list = [str(x) for x in (item.get("aaaa") or [])][:100]
                ns_list = [sanitize_domain(str(x)) for x in (item.get("ns") or [])][:30]
                mx_list = [str(x) for x in (item.get("mx") or [])][:30]
                txt_list = [str(x) for x in (item.get("txt") or [])][:30]
                raw_cnames = list(item.get("cnames") or [])

                # Normalize list-of-str vs list-of-dict CNAME hops cleanly
                dict_links: List[Dict[str, object]] = []
                prev_src = dom
                for c_item in raw_cnames[: config.max_cname_depth + 2]:
                    if isinstance(c_item, dict):
                        dict_links.append(c_item)
                    else:
                        tgt = sanitize_domain(str(c_item))
                        dict_links.append({"source": prev_src, "target": tgt, "ttl": item.get("min_ttl") or 300})
                        prev_src = tgt

                hops, final_cname, has_loop = bounded_cname_trace(dom, dict_links, max_depth=config.max_cname_depth)
                cname_targets = [str(h["target"]) for h in hops]
                if has_loop:
                    warnings.append(f"CNAME loop detected and truncated for '{dom}'.")

                total_ips = len(a_list) + len(aaaa_list)
                dist_mode = "single_endpoint"
                if hops and any("elb" in t or "cloudfront" in t or "akamai" in t or "fastly" in t for t in cname_targets):
                    dist_mode = "edge_cname_distribution"
                elif total_ips > 1:
                    dist_mode = "dns_multi_ip_distribution"

                dns_prov: Optional[str] = None
                for ns in ns_list:
                    for rule in self.rules.method_rules(InfraMatchingMethod.NS_PATTERN):
                        if not rule.is_builtin and config.allow_custom_rules is False:
                            continue
                        pat = self.rules.get_compiled(rule.rule_id)
                        if pat and pat.search(ns):
                            dns_prov = rule.provider_name
                            emit(
                                dom,
                                rule.provider_id,
                                rule.provider_name,
                                rule.category,
                                rule_id=rule.rule_id,
                                rule_ver=rule.rule_version,
                                source_stage=item["stage"],
                                evidence_source=InfraEvidenceSource.DNS_NS,
                                matching_method=InfraMatchingMethod.NS_PATTERN,
                                source_location=f"{dom} NS",
                                matched_pattern=f"NS {ns}",
                                weight=rule.confidence_weight * config.dns_evidence_weight,
                            )

                dns_chains.append(
                    DnsCnameChainRecord(
                        session_id=session_id,
                        domain=dom,
                        initial_hostname=dom,
                        final_target=final_cname,
                        hop_count=len(hops),
                        chain_hops=hops,
                        a_records=a_list,
                        aaaa_records=aaaa_list,
                        nameservers=ns_list,
                        mx_records=mx_list,
                        txt_records=txt_list,
                        dns_provider=dns_prov,
                        registrar=item.get("registrar"),
                        traffic_distribution=dist_mode,
                        min_ttl=item.get("min_ttl"),
                        has_loop=has_loop,
                    )
                )

                if total_ips > 1 and config.enable_load_balancer_identification is not False:
                    emit(
                        dom,
                        "dns_traffic_distribution",
                        "DNS Multi-IP Distribution",
                        InfraCategory.LOAD_BALANCER,
                        rule_id="dns.distribution.multi_ip",
                        rule_ver="1.0.0",
                        source_stage=item["stage"],
                        evidence_source=InfraEvidenceSource.DNS_A_AAAA,
                        matching_method=InfraMatchingMethod.DNS_DISTRIBUTION_ANALYSIS,
                        source_location=f"{dom} A/AAAA",
                        matched_pattern=f"{total_ips} A/AAAA addresses observed ({', '.join((a_list + aaaa_list)[:4])})",
                        weight=0.74,
                        ips=a_list + aaaa_list,
                    )

                for cname_tgt in cname_targets:
                    # 1. Reuse Stage 15 pattern_matcher
                    for cev in pattern_matcher.match_hostname(cname_tgt, evidence_type=None) if hasattr(pattern_matcher, "match_hostname") else []:
                        pass
                    # 2. Structured Stage 39 CNAME suffix rules
                    for rule in self.rules.method_rules(InfraMatchingMethod.CNAME_SUFFIX_REGEX):
                        if not rule.is_builtin and config.allow_custom_rules is False:
                            continue
                        pat = self.rules.get_compiled(rule.rule_id)
                        if pat and pat.search(cname_tgt):
                            emit(
                                dom,
                                rule.provider_id,
                                rule.provider_name,
                                rule.category,
                                rule_id=rule.rule_id,
                                rule_ver=rule.rule_version,
                                source_stage=item["stage"],
                                evidence_source=InfraEvidenceSource.DNS_CNAME,
                                matching_method=InfraMatchingMethod.CNAME_SUFFIX_REGEX,
                                source_location=f"{dom} CNAME -> {cname_tgt}",
                                matched_pattern=f"CNAME {cname_tgt}",
                                weight=rule.confidence_weight * config.dns_evidence_weight,
                                ips=a_list + aaaa_list,
                                cnames=cname_targets,
                                origin_hint=OriginEdgeState.EDGE_STRONGLY_INDICATED if rule.category == InfraCategory.CDN else None,
                            )

                # Inspect A/AAAA IPs via Stage 15 dataset matcher cleanly even when full ASN dossiers omitted
                if not raw_ip_asn_records and not network_dossiers:
                    for ip_val in a_list + aaaa_list:
                        _process_ip_record(dom, ip_val, None, None, None, None, None, item["stage"])

        # === 2. Stage 14 IP/ASN/RDAP Dossiers & Raw Network Records ===
        if config.enable_asn_classification is not False:
            for ndos in (network_dossiers or [])[: config.max_domains_processed]:
                if _cancelled():
                    break
                dom = ndos.associated_domains[0] if ndos.associated_domains else seed_dom
                _process_ip_record(
                    dom,
                    ndos.ip_info.canonical_ip,
                    ndos.asn_info.asn if ndos.asn_info else None,
                    (ndos.asn_info.org_name or ndos.asn_info.as_name) if ndos.asn_info else None,
                    ndos.cidr_info.cidr if ndos.cidr_info else None,
                    (ndos.rdap_info.org_name or ndos.rdap_info.name) if ndos.rdap_info else None,
                    ndos.geo_info.country_code if ndos.geo_info else None,
                    "stage14",
                )
            for row in (raw_ip_asn_records or [])[: config.max_domains_processed]:
                if _cancelled():
                    break
                _process_ip_record(
                    sanitize_domain(str(row.get("domain") or seed_dom)),
                    str(row.get("ip") or row.get("ip_address") or ""),
                    int(row["asn"]) if row.get("asn") is not None else None,
                    row.get("as_org") or row.get("org_name"),
                    row.get("cidr"),
                    row.get("rdap_org"),
                    row.get("region"),
                    str(row.get("stage") or "stage14"),
                    bool(row.get("is_anycast", False)),
                )

        # === 3. Stage 24 HTTP & Passive Validation Inputs ===
        if config.enable_http_classification is not False:
            http_list: List[Dict[str, Any]] = []
            for obs in (http_observations or []):
                hdrs = dict(obs.headers or {})
                for ho in obs.header_observations:
                    hdrs.setdefault(ho.original_name or ho.name, ho.value)
                http_list.append(
                    {
                        "url": obs.final_url or obs.requested_url,
                        "status_code": obs.status_code,
                        "headers": hdrs,
                        "cookies": [c.name for c in obs.cookies],
                        "body": "",
                        "stage": "stage24",
                    }
                )
            for rr in (raw_http_responses or [])[: config.max_domains_processed]:
                http_list.append(dict(rr))

            # Optional Strictly Bounded Active Validation (opt-in ONLY)
            if (
                config.enable_optional_validation is True
                and config.validation_scope_approved is True
                and validation_fetcher is not None
            ):
                allowed_methods = [
                    m.strip().upper()
                    for m in config.allowed_validation_methods.split(",")
                    if m.strip().upper() in ("HEAD", "GET")
                ] or ["HEAD"]
                target_url = f"https://{seed_dom}/"
                try:
                    safe_url = validate_safe_validation_url(target_url)
                    res = validation_fetcher(
                        safe_url,
                        allowed_methods[0],
                        config.validation_timeout_seconds,
                        config.max_validation_response_bytes,
                    )
                    if isinstance(res, dict):
                        res.setdefault("url", safe_url)
                        res["stage"] = "bounded_optin_validation"
                        res["evidence_source_override"] = InfraEvidenceSource.BOUNDED_OPTIN_VALIDATION
                        http_list.append(res)
                except Exception as exc:
                    warnings.append(f"Bounded opt-in validation blocked/skipped safely: {exc}")

            for hrow in http_list:
                if _cancelled():
                    break
                url_s = str(hrow.get("url") or f"https://{seed_dom}/")
                dom = sanitize_domain(url_s)
                if not wildcard and not hosts_match_boundary(dom, seed_dom):
                    continue
                hdrs = dict(hrow.get("headers") or {})
                cookies = list(hrow.get("cookies") or [])
                body = str(hrow.get("body") or "")[:65536]
                st_code = hrow.get("status_code")
                stage_lbl = str(hrow.get("stage") or "stage24")
                override_src = hrow.get("evidence_source_override")

                for raw_hk, raw_hv in hdrs.items():
                    hname, safe_hval = sanitize_header_pair(str(raw_hk), str(raw_hv))
                    if safe_hval == "[REDACTED]":
                        continue
                    for rule in self.rules.header_rules_for(hname):
                        if not rule.is_builtin and config.allow_custom_rules is False:
                            continue
                        pat = self.rules.get_compiled(rule.rule_id)
                        if pat and pat.search(safe_hval):
                            emit(
                                dom,
                                rule.provider_id,
                                rule.provider_name,
                                rule.category,
                                rule_id=rule.rule_id,
                                rule_ver=rule.rule_version,
                                source_stage=stage_lbl,
                                evidence_source=override_src or rule.evidence_source,
                                matching_method=rule.matching_method,
                                source_location=url_s,
                                matched_pattern=f"{hname}: {safe_hval[:100]}",
                                raw_excerpt=f"{hname}: {safe_hval}",
                                weight=rule.confidence_weight * config.http_evidence_weight,
                                spoofable=rule.spoofable,
                                waf_product=rule.waf_product,
                                proxy_product=rule.proxy_product,
                                application=f"https://{dom}",
                                origin_hint=OriginEdgeState.EDGE_STRONGLY_INDICATED if rule.category == InfraCategory.CDN else None,
                            )

                for c_raw in cookies:
                    cname = c_raw.split("=", 1)[0].strip()
                    if not cname:
                        continue
                    for rule in self.rules.method_rules(InfraMatchingMethod.HTTP_COOKIE_NAME):
                        if not rule.is_builtin and config.allow_custom_rules is False:
                            continue
                        pat = self.rules.get_compiled(rule.rule_id)
                        if pat and pat.search(cname):
                            emit(
                                dom,
                                rule.provider_id,
                                rule.provider_name,
                                rule.category,
                                rule_id=rule.rule_id,
                                rule_ver=rule.rule_version,
                                source_stage=stage_lbl,
                                evidence_source=override_src or InfraEvidenceSource.HTTP_COOKIE_NAME,
                                matching_method=InfraMatchingMethod.HTTP_COOKIE_NAME,
                                source_location=url_s,
                                matched_pattern=f"cookie:{cname}",
                                weight=rule.confidence_weight * config.http_evidence_weight,
                                waf_product=rule.waf_product,
                                proxy_product=rule.proxy_product,
                                application=f"https://{dom}",
                            )

                # Passive WAF response behavior / challenge block patterns (no attack payloads!)
                if body or (st_code in (403, 406, 429, 503)):
                    search_txt = f"HTTP {st_code or ''} {body}"
                    for rule in self.rules.method_rules(InfraMatchingMethod.WAF_RESPONSE_PATTERN):
                        if not rule.is_builtin and config.allow_custom_rules is False:
                            continue
                        pat = self.rules.get_compiled(rule.rule_id)
                        if pat and pat.search(search_txt):
                            emit(
                                dom,
                                rule.provider_id,
                                rule.provider_name,
                                InfraCategory.WAF,
                                rule_id=rule.rule_id,
                                rule_ver=rule.rule_version,
                                source_stage=stage_lbl,
                                evidence_source=InfraEvidenceSource.HTTP_WAF_BEHAVIOR,
                                matching_method=InfraMatchingMethod.WAF_RESPONSE_PATTERN,
                                source_location=url_s,
                                matched_pattern=f"HTTP {st_code or ''} WAF indicator",
                                raw_excerpt=search_txt[:200],
                                weight=rule.confidence_weight * config.http_evidence_weight,
                                waf_product=rule.waf_product,
                                application=f"https://{dom}",
                            )

        # === 4. Stages 17 & 21 Certificates & TLS Observations ===
        if config.enable_tls_classification is not False:
            def _ingest_cert(dom: str, issuer_org: Optional[str], subj_cn: Optional[str], sans: List[str], sha: Optional[str], tls_ver: Optional[str], cipher: Optional[str], alpn: Optional[str], stage_s: str) -> None:
                is_shared = len(sans) >= 8 or bool(issuer_org and any(k in issuer_org.lower() for k in ("cloudflare", "amazon", "google trust", "digicert")))
                matched_pid: Optional[str] = None
                low_iss = (issuer_org or "").lower()
                for key, pid in (("cloudflare", "cloudflare_cdn"), ("amazon", "amazon_cloudfront"), ("google", "google_cloud_cdn")):
                    if key in low_iss:
                        matched_pid = pid
                        break
                tls_corrs.append(
                    TlsCorrelationRecord(
                        session_id=session_id,
                        domain=dom,
                        issuer_org=issuer_org,
                        subject_cn=subj_cn,
                        san_domains=sans[:50],
                        san_count=len(sans),
                        cert_sha256=sha,
                        tls_version=tls_ver,
                        cipher_suite=cipher,
                        alpn=alpn,
                        shared_edge_cert=is_shared,
                        matched_provider_id=matched_pid,
                    )
                )
                if matched_pid:
                    pid_info = self.rules.get_provider(matched_pid)
                    if pid_info:
                        emit(
                            dom,
                            matched_pid,
                            pid_info.canonical_name,
                            pid_info.category,
                            rule_id=f"tls.cert.{matched_pid}",
                            rule_ver="1.0.0",
                            source_stage=stage_s,
                            evidence_source=InfraEvidenceSource.TLS_CERTIFICATE,
                            matching_method=InfraMatchingMethod.TLS_ISSUER_SAN_MATCH,
                            source_location=f"tls://{dom}:443",
                            matched_pattern=f"TLS Issuer={issuer_org} SANs={len(sans)}",
                            weight=0.68 * config.tls_evidence_weight,
                            origin_hint=OriginEdgeState.SHARED_INFRASTRUCTURE if is_shared else None,
                        )

            for cdos in (certificate_dossiers or []):
                crec = cdos.active_certificate
                if crec:
                    _ingest_cert(
                        sanitize_domain(cdos.target),
                        crec.issuer_org or crec.issuer_cn,
                        crec.subject_cn,
                        [s.normalized_value for s in crec.san_entries],
                        crec.fingerprint_sha256,
                        None,
                        None,
                        None,
                        "stage17",
                    )
            for tobs in (tls_observations or []):
                lcert = tobs.leaf_certificate
                _ingest_cert(
                    sanitize_domain(tobs.target_host),
                    (lcert.issuer_org or lcert.issuer_cn) if lcert else None,
                    lcert.subject_cn if lcert else None,
                    [s.normalized_value for s in lcert.san_entries] if lcert else [],
                    lcert.fingerprint_sha256 if lcert else None,
                    tobs.negotiated_protocol,
                    tobs.negotiated_cipher,
                    (getattr(tobs.alpn_result, "negotiated", None) or getattr(tobs.alpn_result, "selected_protocol", None)) if tobs.alpn_result else None,
                    "stage21",
                )

        # === 5. Stages 19-20 Services & Versions ===
        for sobs in (service_observations or []):
            prod = (sobs.product or "").lower()
            dom = sanitize_domain(sobs.hostname or sobs.target)
            for key, (pid, pname, pcat) in _PROVIDER_ALIAS_NORM.items():
                if key in prod:
                    emit(
                        dom,
                        pid,
                        pname,
                        pcat,
                        rule_id=f"stage19.service.{pid}",
                        rule_ver="1.0.0",
                        source_stage="stage19",
                        evidence_source=InfraEvidenceSource.STAGE20_SERVICE,
                        matching_method=InfraMatchingMethod.HTTP_HEADER_REGEX,
                        source_location=f"{sobs.canonical_ip}:{sobs.port}",
                        matched_pattern=f"port={sobs.port} product={sobs.product}",
                        weight=0.84,
                        proxy_product=sobs.product if pcat == InfraCategory.REVERSE_PROXY else None,
                        ips=[sobs.canonical_ip] if sobs.canonical_ip else [],
                    )

        for vobs in (version_observations or []):
            prod = (vobs.product or "").lower()
            dom = sanitize_domain(vobs.target)
            for key, (pid, pname, pcat) in _PROVIDER_ALIAS_NORM.items():
                if key in prod:
                    emit(
                        dom,
                        pid,
                        pname,
                        pcat,
                        rule_id=f"stage20.version.{pid}",
                        rule_ver="1.0.0",
                        source_stage="stage20",
                        evidence_source=InfraEvidenceSource.STAGE20_SERVICE,
                        matching_method=InfraMatchingMethod.HTTP_HEADER_REGEX,
                        source_location=f"{vobs.canonical_ip}:{vobs.port}",
                        matched_pattern=f"product={vobs.product} disclosure={vobs.disclosure_state.value}",
                        weight=0.86,
                        proxy_product=vobs.product if pcat == InfraCategory.REVERSE_PROXY else None,
                        ips=[vobs.canonical_ip] if vobs.canonical_ip else [],
                    )

        # === 6. Reuse Stage 38 Detections Without Duplicating Stage 38 Tech Records ===
        if config.enable_stage38_reuse is not False:
            if stage38_session_id:
                s38_list = [tech_intel_service.get_session(stage38_session_id)]
            else:
                try:
                    s38_list = [
                        tech_intel_service.get_session(row["session_id"])
                        for row in tech_intel_service.list_sessions(limit=15)
                    ]
                except Exception:
                    s38_list = list(getattr(tech_intel_service, "_sessions", {}).values())[:15]
            for s38 in [s for s in s38_list if s]:
                s38_dom = sanitize_domain(s38.target)
                if not wildcard and not hosts_match_boundary(s38_dom, seed_dom):
                    continue
                for det in s38.detections:
                    if det.is_false_positive:
                        continue
                    if det.category.value not in ("cdn_hosting_edge", "reverse_proxy", "web_server"):
                        continue
                    low_name = det.canonical_name.lower()
                    matched = None
                    for key, val in _PROVIDER_ALIAS_NORM.items():
                        if key in low_name:
                            matched = val
                            break
                    if not matched:
                        continue
                    pid, pname, pcat = matched
                    dom = sanitize_domain(det.application)
                    emit(
                        dom,
                        pid,
                        pname,
                        pcat,
                        rule_id=f"stage38.reuse.{det.tech_id}",
                        rule_ver=det.rule_version,
                        source_stage="stage38",
                        evidence_source=InfraEvidenceSource.STAGE38_TECH_DETECTION,
                        matching_method=InfraMatchingMethod.STAGE38_TECH_MAP,
                        source_location=det.application,
                        matched_pattern=f"Stage38 {det.canonical_name} ({det.detection_state.value})",
                        weight=min(0.92, det.confidence),
                        spoofable=("weak" in det.detection_state.value),
                        proxy_product=det.canonical_name if pcat == InfraCategory.REVERSE_PROXY else None,
                        application=det.application,
                        tech_ids=[det.tech_id],
                    )

        return signals, dns_chains, asn_ips, tls_corrs, warnings
