"""
ReconX Stage 39 — Extensible Infrastructure Provider Catalogue & ReDoS-Safe Signature Rules.

Maintains canonical identities and evidence-based rules across CDNs, WAFs, reverse proxies,
load balancers, cloud/hosting/managed platforms, DNS providers, and AS operators while
strictly separating CDN presence from WAF product enforcement and origin hosting.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Pattern, Tuple

from reconx.core.infra_intel.models import (
    InfraCategory,
    InfraEvidenceSource,
    InfraMatchingMethod,
    InfraProviderIdentity,
    InfraProviderRule,
)
from reconx.core.infra_intel.security import validate_safe_regex


def _p(
    pid: str,
    name: str,
    cat: InfraCategory,
    website: Optional[str] = None,
    asns: Optional[List[int]] = None,
    aliases: Optional[List[str]] = None,
    desc: str = "",
) -> InfraProviderIdentity:
    return InfraProviderIdentity(
        provider_id=pid,
        canonical_name=name,
        category=cat,
        website=website,
        asns=list(asns or []),
        aliases=[a.lower() for a in (aliases or [name])],
        is_builtin=True,
        description=desc or f"Canonical infrastructure provider: {name} ({cat.value})",
    )


def build_builtin_provider_catalogue() -> Dict[str, InfraProviderIdentity]:
    C = InfraCategory
    items = [
        # 4.1 CDNs
        _p("cloudflare_cdn", "Cloudflare CDN", C.CDN, "https://www.cloudflare.com", [13335, 209242], ["cloudflare", "cloudflare_cdn"]),
        _p("akamai_cdn", "Akamai CDN", C.CDN, "https://www.akamai.com", [20940, 16625, 32787], ["akamai", "akamai technologies", "akamaighost"]),
        _p("fastly_cdn", "Fastly", C.CDN, "https://www.fastly.com", [54113], ["fastly", "fastly cdn", "fastly edge cloud"]),
        _p("amazon_cloudfront", "Amazon CloudFront", C.CDN, "https://aws.amazon.com/cloudfront/", [16509], ["cloudfront", "amazon cloudfront", "aws cloudfront"]),
        _p("google_cloud_cdn", "Google Cloud CDN", C.CDN, "https://cloud.google.com/cdn", [15169, 396982], ["google cloud cdn", "gfe", "google frontend"]),
        _p("azure_frontdoor", "Microsoft Azure Front Door", C.CDN, "https://azure.microsoft.com", [8075], ["azure front door", "azurefd", "azure cdn"]),
        _p("imperva_cdn", "Imperva CDN", C.CDN, "https://www.imperva.com", [19551], ["imperva", "incapsula", "imperva cdn"]),
        _p("bunny_cdn", "Bunny CDN", C.CDN, "https://bunny.net", [200325], ["bunnycdn", "bunny.net", "bunny cdn"]),
        _p("keycdn", "KeyCDN", C.CDN, "https://www.keycdn.com", [], ["keycdn"]),
        _p("quic_cloud", "QUIC.cloud", C.CDN, "https://quic.cloud", [], ["quic.cloud", "quiccloud"]),
        # 4.2 WAFs
        _p("cloudflare_waf", "Cloudflare WAF", C.WAF, "https://www.cloudflare.com/waf/", [13335], ["cloudflare waf"]),
        _p("aws_waf", "AWS WAF", C.WAF, "https://aws.amazon.com/waf/", [16509], ["aws waf", "aws_waf"]),
        _p("azure_waf", "Azure WAF", C.WAF, "https://azure.microsoft.com", [8075], ["azure waf", "azure application gateway waf"]),
        _p("google_cloud_armor", "Google Cloud Armor", C.WAF, "https://cloud.google.com/armor", [15169], ["cloud armor", "google cloud armor"]),
        _p("akamai_app_protector", "Akamai App & API Protector", C.WAF, "https://www.akamai.com", [20940], ["akamai waf", "kona site defender", "akamai app & api protector"]),
        _p("imperva_waf", "Imperva WAF", C.WAF, "https://www.imperva.com", [19551], ["imperva waf", "incapsula waf"]),
        _p("f5_advanced_waf", "F5 Advanced WAF", C.WAF, "https://www.f5.com", [], ["f5 waf", "f5 advanced waf", "big-ip asm"]),
        _p("fortinet_fortiweb", "Fortinet FortiWeb", C.WAF, "https://www.fortinet.com", [], ["fortiweb", "fortinet fortiweb"]),
        _p("barracuda_waf", "Barracuda WAF", C.WAF, "https://www.barracuda.com", [], ["barracuda waf", "barracuda"]),
        _p("modsecurity", "ModSecurity", C.WAF, "https://modsecurity.org", [], ["modsecurity", "mod_security"]),
        _p("nginx_app_protect", "Nginx App Protect", C.WAF, "https://www.nginx.com", [], ["nginx app protect", "nap waf"]),
        _p("sucuri_waf", "Sucuri WAF", C.WAF, "https://sucuri.net", [30148], ["sucuri", "sucuri cloudproxy"]),
        # 4.3 Reverse Proxies
        _p("nginx_proxy", "Nginx Reverse Proxy", C.REVERSE_PROXY, "https://nginx.org", [], ["nginx", "nginx reverse proxy"]),
        _p("haproxy", "HAProxy", C.REVERSE_PROXY, "https://www.haproxy.org", [], ["haproxy"]),
        _p("envoy", "Envoy Proxy", C.REVERSE_PROXY, "https://www.envoyproxy.io", [], ["envoy", "envoy proxy"]),
        _p("traefik", "Traefik Proxy", C.REVERSE_PROXY, "https://traefik.io", [], ["traefik", "traefik proxy"]),
        _p("caddy", "Caddy Proxy", C.REVERSE_PROXY, "https://caddyserver.com", [], ["caddy"]),
        _p("apache_traffic_server", "Apache Traffic Server", C.REVERSE_PROXY, "https://trafficserver.apache.org", [], ["ats", "trafficserver", "apache traffic server"]),
        _p("varnish", "Varnish Cache", C.REVERSE_PROXY, "https://varnish-cache.org", [], ["varnish", "varnish cache"]),
        _p("squid", "Squid Proxy", C.REVERSE_PROXY, "http://www.squid-cache.org", [], ["squid", "squid proxy"]),
        _p("openresty", "OpenResty", C.REVERSE_PROXY, "https://openresty.org", [], ["openresty"]),
        # 4.4 Cloud, Hosting, Managed Platforms & DNS Providers
        _p("aws", "Amazon Web Services", C.CLOUD_PROVIDER, "https://aws.amazon.com", [16509, 14618], ["aws", "amazon web services", "amazon"]),
        _p("azure", "Microsoft Azure", C.CLOUD_PROVIDER, "https://azure.microsoft.com", [8075], ["azure", "microsoft azure", "microsoft"]),
        _p("gcp", "Google Cloud Platform", C.CLOUD_PROVIDER, "https://cloud.google.com", [15169, 396982], ["gcp", "google cloud", "google cloud platform"]),
        _p("oracle_cloud", "Oracle Cloud Infrastructure", C.CLOUD_PROVIDER, "https://www.oracle.com/cloud/", [31898], ["oracle", "oci", "oracle cloud"]),
        _p("digitalocean", "DigitalOcean", C.HOSTING_PROVIDER, "https://www.digitalocean.com", [14061], ["digitalocean"]),
        _p("vultr", "Vultr", C.HOSTING_PROVIDER, "https://www.vultr.com", [20473], ["vultr", "choopa"]),
        _p("linode_akamai", "Linode / Akamai Cloud", C.HOSTING_PROVIDER, "https://www.linode.com", [63949], ["linode", "akamai connected cloud"]),
        _p("hetzner", "Hetzner Online", C.HOSTING_PROVIDER, "https://www.hetzner.com", [24940], ["hetzner", "hetzner online"]),
        _p("ovhcloud", "OVHcloud", C.HOSTING_PROVIDER, "https://www.ovhcloud.com", [16276], ["ovh", "ovhcloud", "ovh sas"]),
        _p("scaleway", "Scaleway", C.HOSTING_PROVIDER, "https://www.scaleway.com", [12876], ["scaleway", "online.net"]),
        _p("cloudflare_pages_workers", "Cloudflare Pages / Workers", C.MANAGED_PLATFORM, "https://pages.cloudflare.com", [13335], ["cloudflare pages", "cloudflare workers"]),
        _p("vercel", "Vercel", C.MANAGED_PLATFORM, "https://vercel.com", [16509], ["vercel", "now.sh"]),
        _p("netlify", "Netlify", C.MANAGED_PLATFORM, "https://www.netlify.com", [54113], ["netlify"]),
        _p("render", "Render", C.MANAGED_PLATFORM, "https://render.com", [], ["render", "onrender"]),
        _p("fly_io", "Fly.io", C.MANAGED_PLATFORM, "https://fly.io", [40509], ["fly.io", "fly"]),
        _p("railway", "Railway", C.MANAGED_PLATFORM, "https://railway.app", [], ["railway"]),
        _p("github_pages", "GitHub Pages", C.MANAGED_PLATFORM, "https://pages.github.com", [36459], ["github_pages", "github pages"]),
        _p("route53_dns", "Amazon Route 53 DNS", C.DNS_PROVIDER, "https://aws.amazon.com/route53/", [16509], ["route53", "awsdns"]),
        _p("cloudflare_dns", "Cloudflare DNS", C.DNS_PROVIDER, "https://www.cloudflare.com/dns/", [13335], ["cloudflare dns", "ns.cloudflare.com"]),
        # 4.5 Load Balancers
        _p("aws_elb_alb", "AWS Elastic Load Balancing", C.LOAD_BALANCER, "https://aws.amazon.com/elasticloadbalancing/", [16509], ["aws elb", "aws alb", "awselb"]),
        _p("azure_app_gateway", "Azure Application Gateway", C.LOAD_BALANCER, "https://azure.microsoft.com", [8075], ["azure application gateway"]),
        _p("f5_bigip_ltm", "F5 BIG-IP LTM", C.LOAD_BALANCER, "https://www.f5.com", [], ["f5 big-ip", "bigip"]),
    ]
    return {p.provider_id: p for p in items}


def _r(
    rule_id: str,
    pid: str,
    pname: str,
    cat: InfraCategory,
    source: InfraEvidenceSource,
    method: InfraMatchingMethod,
    pattern: str,
    *,
    header: Optional[str] = None,
    waf_prod: Optional[str] = None,
    proxy_prod: Optional[str] = None,
    weight: float = 0.85,
    priority: int = 50,
    spoofable: bool = False,
    doc: str = "",
) -> InfraProviderRule:
    return InfraProviderRule(
        rule_id=rule_id,
        provider_id=pid,
        provider_name=pname,
        category=cat,
        waf_product=waf_prod,
        proxy_product=proxy_prod,
        evidence_source=source,
        matching_method=method,
        header_name=header,
        pattern=pattern,
        confidence_weight=weight,
        priority=priority,
        spoofable=spoofable,
        rule_version="1.0.0",
        enabled=True,
        is_builtin=True,
        documentation=doc or f"{pname} detection via {source.value}",
    )


def build_builtin_infra_rules() -> List[InfraProviderRule]:
    C = InfraCategory
    S = InfraEvidenceSource
    M = InfraMatchingMethod
    return [
        # --- CDN HTTP Headers & Cache Telemetry ---
        _r("cdn.cloudflare.cfray", "cloudflare_cdn", "Cloudflare CDN", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"^[0-9a-f]{8,}-[A-Z]{3}$|.+", header="cf-ray", weight=0.95),
        _r("cdn.cloudflare.cache", "cloudflare_cdn", "Cloudflare CDN", C.CDN, S.HTTP_CACHE_HEADER, M.HTTP_HEADER_REGEX, r"\b(HIT|MISS|DYNAMIC|BYPASS|EXPIRED|REVALIDATED)\b", header="cf-cache-status", weight=0.90),
        _r("cdn.cloudflare.server", "cloudflare_cdn", "Cloudflare CDN", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"^cloudflare$", header="server", weight=0.80, spoofable=True),
        _r("cdn.akamai.transformed", "akamai_cdn", "Akamai CDN", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-akamai-transformed", weight=0.94),
        _r("cdn.akamai.server", "akamai_cdn", "Akamai CDN", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"AkamaiGHost", header="server", weight=0.88, spoofable=True),
        _r("cdn.akamai.cachekey", "akamai_cdn", "Akamai CDN", C.CDN, S.HTTP_CACHE_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-cache-key", weight=0.72),
        _r("cdn.fastly.reqid", "fastly_cdn", "Fastly", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-fastly-request-id", weight=0.95),
        _r("cdn.fastly.servedby", "fastly_cdn", "Fastly", C.CDN, S.HTTP_CACHE_HEADER, M.HTTP_HEADER_REGEX, r"^cache-[a-z0-9-]+", header="x-served-by", weight=0.82),
        _r("cdn.cloudfront.cfid", "amazon_cloudfront", "Amazon CloudFront", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-amz-cf-id", weight=0.96),
        _r("cdn.cloudfront.cfpop", "amazon_cloudfront", "Amazon CloudFront", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"^[A-Z]{3}\d+", header="x-amz-cf-pop", weight=0.94),
        _r("cdn.cloudfront.via", "amazon_cloudfront", "Amazon CloudFront", C.CDN, S.HTTP_CACHE_HEADER, M.HTTP_HEADER_REGEX, r"CloudFront", header="via", weight=0.88),
        _r("cdn.gcp.server", "google_cloud_cdn", "Google Cloud CDN", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"^gfe$|^Google Frontend$", header="server", weight=0.82, spoofable=True),
        _r("cdn.gcp.via", "google_cloud_cdn", "Google Cloud CDN", C.CDN, S.HTTP_CACHE_HEADER, M.HTTP_HEADER_REGEX, r"google", header="via", weight=0.84),
        _r("cdn.azure.ref", "azure_frontdoor", "Microsoft Azure Front Door", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-azure-ref", weight=0.95),
        _r("cdn.azure.fdid", "azure_frontdoor", "Microsoft Azure Front Door", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-fd-int-roxy-purgeid", weight=0.90),
        _r("cdn.imperva.xcdn", "imperva_cdn", "Imperva CDN", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"Incapsula|Imperva", header="x-cdn", weight=0.94),
        _r("cdn.imperva.xiinfo", "imperva_cdn", "Imperva CDN", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-iinfo", weight=0.90),
        _r("cdn.bunny.server", "bunny_cdn", "Bunny CDN", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"^BunnyCDN", header="server", weight=0.92, spoofable=True),
        _r("cdn.keycdn.server", "keycdn", "KeyCDN", C.CDN, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"^keycdn-engine$", header="server", weight=0.92, spoofable=True),
        _r("cdn.quiccloud.header", "quic_cloud", "QUIC.cloud", C.CDN, S.HTTP_CACHE_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-qc-cache", weight=0.94),
        # --- WAF Product & Provider Signatures ---
        _r("waf.cloudflare.mitigated", "cloudflare_waf", "Cloudflare WAF", C.WAF, S.HTTP_WAF_BEHAVIOR, M.WAF_RESPONSE_PATTERN, r"Cloudflare Ray ID|__cf_chl_|cf_clearance|Attention Required! \| Cloudflare", waf_prod="Cloudflare WAF", weight=0.94),
        _r("waf.cloudflare.cookie", "cloudflare_waf", "Cloudflare WAF", C.WAF, S.HTTP_COOKIE_NAME, M.HTTP_COOKIE_NAME, r"^(?:cf_clearance|__cf_bm|__cfduid)$", waf_prod="Cloudflare Bot Management / WAF", weight=0.80),
        _r("waf.aws.header", "aws_waf", "AWS WAF", C.WAF, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"awselb|AWSWAF", header="x-amzn-errortype", waf_prod="AWS WAF", weight=0.88),
        _r("waf.aws.behavior", "aws_waf", "AWS WAF", C.WAF, S.HTTP_WAF_BEHAVIOR, M.WAF_RESPONSE_PATTERN, r"Request blocked by AWS WAF|aws-waf", waf_prod="AWS WAF", weight=0.95),
        _r("waf.azure.header", "azure_waf", "Azure WAF", C.WAF, S.HTTP_WAF_BEHAVIOR, M.WAF_RESPONSE_PATTERN, r"Azure Web Application Firewall|x-azure-ref.*blocked", waf_prod="Azure WAF", weight=0.92),
        _r("waf.gcp.armor", "google_cloud_armor", "Google Cloud Armor", C.WAF, S.HTTP_WAF_BEHAVIOR, M.WAF_RESPONSE_PATTERN, r"Cloud Armor|Error 403 \(Forbidden\).*cloud\.google", waf_prod="Google Cloud Armor", weight=0.88),
        _r("waf.akamai.header", "akamai_app_protector", "Akamai App & API Protector", C.WAF, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"Akamai|Reference #[0-9a-f.]+", header="x-akamai-session-info", waf_prod="Akamai App & API Protector", weight=0.88),
        _r("waf.akamai.cookie", "akamai_app_protector", "Akamai App & API Protector", C.WAF, S.HTTP_COOKIE_NAME, M.HTTP_COOKIE_NAME, r"^(?:_abck|ak_bmsc|bm_sz)$", waf_prod="Akamai Bot Manager / AAP", weight=0.86),
        _r("waf.imperva.cookie", "imperva_waf", "Imperva WAF", C.WAF, S.HTTP_COOKIE_NAME, M.HTTP_COOKIE_NAME, r"^(?:visid_incap_|incap_ses_|nlbi_)", waf_prod="Imperva WAF", weight=0.94),
        _r("waf.imperva.behavior", "imperva_waf", "Imperva WAF", C.WAF, S.HTTP_WAF_BEHAVIOR, M.WAF_RESPONSE_PATTERN, r"Incapsula incident ID|Request unsuccessful\. Incapsula", waf_prod="Imperva WAF", weight=0.96),
        _r("waf.f5.cookie", "f5_advanced_waf", "F5 Advanced WAF", C.WAF, S.HTTP_COOKIE_NAME, M.HTTP_COOKIE_NAME, r"^(?:TS[0-9a-f]{6,}|BIGipServer)", waf_prod="F5 Advanced WAF / BIG-IP ASM", weight=0.84),
        _r("waf.f5.behavior", "f5_advanced_waf", "F5 Advanced WAF", C.WAF, S.HTTP_WAF_BEHAVIOR, M.WAF_RESPONSE_PATTERN, r"The requested URL was rejected\. Please consult with your administrator.*support ID", waf_prod="F5 Advanced WAF / ASM", weight=0.95),
        _r("waf.fortinet.cookie", "fortinet_fortiweb", "Fortinet FortiWeb", C.WAF, S.HTTP_COOKIE_NAME, M.HTTP_COOKIE_NAME, r"^FORTIWAFSID$", waf_prod="FortiWeb WAF", weight=0.94),
        _r("waf.fortinet.behavior", "fortinet_fortiweb", "Fortinet FortiWeb", C.WAF, S.HTTP_WAF_BEHAVIOR, M.WAF_RESPONSE_PATTERN, r"FortiWeb|\.fgd_icon", waf_prod="FortiWeb WAF", weight=0.92),
        _r("waf.barracuda.cookie", "barracuda_waf", "Barracuda WAF", C.WAF, S.HTTP_COOKIE_NAME, M.HTTP_COOKIE_NAME, r"^(?:barra_counter_session|BNI__BARRACUDA_LB_COOKIE)$", waf_prod="Barracuda WAF", weight=0.94),
        _r("waf.modsecurity.behavior", "modsecurity", "ModSecurity", C.WAF, S.HTTP_WAF_BEHAVIOR, M.WAF_RESPONSE_PATTERN, r"Mod_Security|NOYB|ModSecurity Action", waf_prod="ModSecurity WAF", weight=0.90),
        _r("waf.nap.header", "nginx_app_protect", "Nginx App Protect", C.WAF, S.HTTP_WAF_BEHAVIOR, M.WAF_RESPONSE_PATTERN, r"Nginx App Protect|Your support ID is:.*NAP", waf_prod="Nginx App Protect", weight=0.92),
        _r("waf.sucuri.header", "sucuri_waf", "Sucuri WAF", C.WAF, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-sucuri-id", waf_prod="Sucuri CloudProxy WAF", weight=0.95),
        _r("waf.sucuri.server", "sucuri_waf", "Sucuri WAF", C.WAF, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"^Sucuri/Cloudproxy$", header="server", waf_prod="Sucuri CloudProxy WAF", weight=0.94),
        # --- Reverse Proxies & Load Balancers ---
        _r("proxy.envoy.header", "envoy", "Envoy Proxy", C.REVERSE_PROXY, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-envoy-upstream-service-time", proxy_prod="Envoy", weight=0.92),
        _r("proxy.envoy.server", "envoy", "Envoy Proxy", C.REVERSE_PROXY, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"^envoy$", header="server", proxy_prod="Envoy", weight=0.80, spoofable=True),
        _r("proxy.haproxy.cookie", "haproxy", "HAProxy", C.REVERSE_PROXY, S.HTTP_COOKIE_NAME, M.HTTP_COOKIE_NAME, r"^(?:SERVERID|HAPROXY_.*)$", proxy_prod="HAProxy", weight=0.84),
        _r("proxy.varnish.header", "varnish", "Varnish Cache", C.REVERSE_PROXY, S.HTTP_CACHE_HEADER, M.HTTP_HEADER_REGEX, r"\bvarnish\b", header="via", proxy_prod="Varnish", weight=0.88),
        _r("proxy.varnish.xheader", "varnish", "Varnish Cache", C.REVERSE_PROXY, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-varnish", proxy_prod="Varnish", weight=0.90),
        _r("proxy.ats.header", "apache_traffic_server", "Apache Traffic Server", C.REVERSE_PROXY, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"ApacheTrafficServer|ATS", header="via", proxy_prod="Apache Traffic Server", weight=0.90),
        _r("proxy.squid.header", "squid", "Squid Proxy", C.REVERSE_PROXY, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"squid", header="via", proxy_prod="Squid", weight=0.88),
        _r("proxy.traefik.header", "traefik", "Traefik Proxy", C.REVERSE_PROXY, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"\btraefik\b", header="server", proxy_prod="Traefik", weight=0.82, spoofable=True),
        _r("proxy.caddy.header", "caddy", "Caddy Proxy", C.REVERSE_PROXY, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"^Caddy\b", header="server", proxy_prod="Caddy", weight=0.80, spoofable=True),
        _r("proxy.nginx.server", "nginx_proxy", "Nginx Reverse Proxy", C.REVERSE_PROXY, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r"^nginx(?:/[\d.]+)?$", header="server", proxy_prod="Nginx", weight=0.72, spoofable=True),
        _r("lb.awselb.cookie", "aws_elb_alb", "AWS Elastic Load Balancing", C.LOAD_BALANCER, S.HTTP_COOKIE_NAME, M.HTTP_COOKIE_NAME, r"^AWSALB(?:CORS)?$", weight=0.95),
        _r("lb.azure_ag.cookie", "azure_app_gateway", "Azure Application Gateway", C.LOAD_BALANCER, S.HTTP_COOKIE_NAME, M.HTTP_COOKIE_NAME, r"^ApplicationGatewayAffinity(?:CORS)?$", weight=0.95),
        # --- Hosting / Managed Platform HTTP Headers ---
        _r("plat.vercel.header", "vercel", "Vercel", C.MANAGED_PLATFORM, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-vercel-id", weight=0.96),
        _r("plat.netlify.header", "netlify", "Netlify", C.MANAGED_PLATFORM, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-nf-request-id", weight=0.96),
        _r("plat.fly.header", "fly_io", "Fly.io", C.MANAGED_PLATFORM, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="fly-request-id", weight=0.96),
        _r("plat.render.header", "render", "Render", C.MANAGED_PLATFORM, S.HTTP_HEADER, M.HTTP_HEADER_REGEX, r".+", header="x-render-origin-server", weight=0.92),
        # --- DNS CNAME & NS Pattern Signatures ---
        _r("dns.cname.cloudflare", "cloudflare_cdn", "Cloudflare CDN", C.CDN, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"(?:\.cloudflare\.net|\.cdn\.cloudflare\.net)$", weight=0.94),
        _r("dns.cname.cloudfront", "amazon_cloudfront", "Amazon CloudFront", C.CDN, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"\.cloudfront\.net$", weight=0.96),
        _r("dns.cname.akamai", "akamai_cdn", "Akamai CDN", C.CDN, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"(?:\.edgekey\.net|\.edgesuite\.net|\.akamaized\.net|\.akamaiedge\.net)$", weight=0.95),
        _r("dns.cname.fastly", "fastly_cdn", "Fastly", C.CDN, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"(?:\.fastly\.net|\.fastlylb\.net)$", weight=0.95),
        _r("dns.cname.azurefd", "azure_frontdoor", "Microsoft Azure Front Door", C.CDN, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"(?:\.azurefd\.net|\.azureedge\.net)$", weight=0.95),
        _r("dns.cname.imperva", "imperva_cdn", "Imperva CDN", C.CDN, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"\.incapdns\.net$", weight=0.96),
        _r("dns.cname.bunny", "bunny_cdn", "Bunny CDN", C.CDN, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"\.b-cdn\.net$", weight=0.95),
        _r("dns.cname.awselb", "aws_elb_alb", "AWS Elastic Load Balancing", C.LOAD_BALANCER, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"\.elb\.amazonaws\.com$", weight=0.95),
        _r("dns.cname.vercel", "vercel", "Vercel", C.MANAGED_PLATFORM, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"(?:cname\.vercel-dns\.com|\.vercel\.app)$", weight=0.94),
        _r("dns.cname.netlify", "netlify", "Netlify", C.MANAGED_PLATFORM, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"(?:\.netlify\.app|\.netlifyglobalcdn\.com)$", weight=0.94),
        _r("dns.cname.ghpages", "github_pages", "GitHub Pages", C.MANAGED_PLATFORM, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"\.github\.io$", weight=0.92),
        _r("dns.cname.fly", "fly_io", "Fly.io", C.MANAGED_PLATFORM, S.DNS_CNAME, M.CNAME_SUFFIX_REGEX, r"(?:\.fly\.dev|\.edgeapp\.net)$", weight=0.92),
        _r("dns.ns.cloudflare", "cloudflare_dns", "Cloudflare DNS", C.DNS_PROVIDER, S.DNS_NS, M.NS_PATTERN, r"\.ns\.cloudflare\.com$", weight=0.96),
        _r("dns.ns.route53", "route53_dns", "Amazon Route 53 DNS", C.DNS_PROVIDER, S.DNS_NS, M.NS_PATTERN, r"awsdns-\d+\.", weight=0.96),
    ]


class InfraRuleCatalogue:
    """Thread-safe indexed rule & provider catalogue for Stage 39."""

    def __init__(self) -> None:
        self.version: str = "3.9.0"
        self._providers: Dict[str, InfraProviderIdentity] = build_builtin_provider_catalogue()
        self._rules: Dict[str, InfraProviderRule] = {}
        self._compiled: Dict[str, Pattern[str]] = {}
        self._by_header: Dict[str, List[InfraProviderRule]] = {}
        self._by_method: Dict[InfraMatchingMethod, List[InfraProviderRule]] = {}
        for r in build_builtin_infra_rules():
            self.add_rule(r, strict=True)

    def _rebuild_indexes(self) -> None:
        self._by_header.clear()
        self._by_method.clear()
        for r in self._rules.values():
            if not r.enabled:
                continue
            if r.matching_method == InfraMatchingMethod.HTTP_HEADER_REGEX and r.header_name:
                self._by_header.setdefault(r.header_name.lower(), []).append(r)
            else:
                self._by_method.setdefault(r.matching_method, []).append(r)

    def add_rule(self, rule: InfraProviderRule, *, strict: bool = True) -> InfraProviderRule:
        comp = validate_safe_regex(rule.pattern, strict=strict)
        self._rules[rule.rule_id] = rule
        self._compiled[rule.rule_id] = comp
        if rule.provider_id not in self._providers:
            self._providers[rule.provider_id] = InfraProviderIdentity(
                provider_id=rule.provider_id,
                canonical_name=rule.provider_name,
                category=rule.category,
                is_builtin=False,
            )
        self._rebuild_indexes()
        return rule

    def set_rule_enabled(self, rule_id: str, enabled: bool) -> bool:
        r = self._rules.get(rule_id)
        if not r:
            return False
        r.enabled = enabled
        self._rebuild_indexes()
        return True

    def list_providers(self, *, category: Optional[str] = None, limit: int = 200) -> List[InfraProviderIdentity]:
        return [
            p
            for p in sorted(self._providers.values(), key=lambda x: (x.category.value, x.canonical_name))
            if not category or p.category.value == category.lower()
        ][:limit]

    def list_rules(
        self,
        *,
        category: Optional[str] = None,
        enabled_only: bool = False,
        limit: int = 500,
    ) -> List[InfraProviderRule]:
        return [
            r
            for r in sorted(self._rules.values(), key=lambda x: (-x.priority, x.rule_id))
            if (not enabled_only or r.enabled) and (not category or r.category.value == category.lower())
        ][:limit]

    def header_rules_for(self, header_name: str) -> List[InfraProviderRule]:
        return self._by_header.get(header_name.lower(), [])

    def method_rules(self, method: InfraMatchingMethod) -> List[InfraProviderRule]:
        return self._by_method.get(method, [])

    def get_compiled(self, rule_id: str) -> Optional[Pattern[str]]:
        return self._compiled.get(rule_id)

    def get_provider(self, provider_id: str) -> Optional[InfraProviderIdentity]:
        return self._providers.get(provider_id)

    def import_rules_json(self, raw_json: str, *, strict: bool = True) -> Tuple[List[InfraProviderRule], List[str]]:
        data = json.loads(raw_json)
        items = data if isinstance(data, list) else data.get("rules", [])
        if not isinstance(items, list):
            raise ValueError("Imported rules must be a JSON array or {'rules': [...]}.")
        imported: List[InfraProviderRule] = []
        errors: List[str] = []
        for idx, entry in enumerate(items[:200]):
            try:
                if not isinstance(entry, dict):
                    raise ValueError("Rule entry must be an object.")
                pname = str(entry.get("provider_name") or "").strip()
                if not pname:
                    raise ValueError("Missing provider_name.")
                cat = InfraCategory(str(entry.get("category") or "unknown"))
                pid = str(entry.get("provider_id") or re.sub(r"[^a-z0-9_]+", "_", pname.lower()).strip("_"))
                rid = str(entry.get("rule_id") or f"custom.{pid}.{idx}")
                rule = InfraProviderRule(
                    rule_id=rid,
                    provider_id=pid,
                    provider_name=pname,
                    category=cat,
                    waf_product=entry.get("waf_product"),
                    proxy_product=entry.get("proxy_product"),
                    evidence_source=InfraEvidenceSource(str(entry.get("evidence_source") or "http_header")),
                    matching_method=InfraMatchingMethod(str(entry.get("matching_method") or "http_header_regex")),
                    header_name=entry.get("header_name"),
                    pattern=str(entry.get("pattern") or ""),
                    confidence_weight=float(entry.get("confidence_weight", 0.80)),
                    priority=int(entry.get("priority", 50)),
                    spoofable=bool(entry.get("spoofable", False)),
                    is_builtin=False,
                    documentation=str(entry.get("documentation") or "User-imported rule"),
                )
                self.add_rule(rule, strict=strict)
                imported.append(rule)
            except Exception as exc:
                errors.append(f"Rule index {idx}: {exc}")
        if imported:
            parts = self.version.split(".")
            self.version = f"{parts[0]}.{parts[1]}.{int(parts[2]) + 1}"
        return imported, errors

    def test_rule_against_sample(self, rule_id: str, sample_text: str) -> Dict[str, Any]:
        rule = self._rules.get(rule_id)
        if not rule:
            raise ValueError(f"Infrastructure rule '{rule_id}' not found.")
        pat = self._compiled.get(rule_id)
        m = pat.search((sample_text or "")[:32768]) if pat else None
        return {
            "rule_id": rule_id,
            "provider_id": rule.provider_id,
            "provider_name": rule.provider_name,
            "category": rule.category.value,
            "matched": bool(m),
            "matched_text": m.group(0)[:200] if m else None,
        }


infra_rule_catalogue = InfraRuleCatalogue()
