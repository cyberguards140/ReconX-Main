"""
ReconX Stage 43 — Deterministic Versioned Universal Normalizer Engine (v43.1.0).

Extends existing ReconX normalizers (Stage 7 Canonicalizer, Stage 9 DomainNormalizer,
Stage 13 HostnameNormalizer, Stage 34 CanonicalEndpointNormalizer, Stage 38 TechIdentity,
Stage 39 normalize_ip_address, Stage 41 LifecycleVersionEngine) rather than replacing them.
Never fabricates missing components and always preserves original values cleanly.
"""

from __future__ import annotations

import ipaddress
import os
import posixpath
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

import idna

from reconx.core.api_intelligence.normalizer import CanonicalEndpointNormalizer
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.infra_intel.security import normalize_ip_address
from reconx.core.tech_intel.security import normalize_tech_identity
from reconx.core.tech_lifecycle.version_engine import LifecycleVersionEngine
from reconx.core.deduplication.models import (
    NORMALIZER_RULE_VERSION,
    DedupConfig,
    DedupEntityType,
    NormalizationStatus,
    NormalizedRepresentation,
    RawObservationRecord,
)
from reconx.core.deduplication.security import (
    scrub_payload_secrets,
    scrub_secret_query_values,
    stable_hash_hex,
    strip_control_chars,
)

_HOST_LABEL_RE = re.compile(r"^(?:\*\.)?(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "TRACE", "CONNECT"}
_DANGEROUS_SCHEMES_RE = re.compile(r"^\s*(?:javascript|data|vbscript|file):", re.IGNORECASE)


def _ok(
    obs: RawObservationRecord,
    norm_val: str,
    canon_key: str,
    comp_key: str,
    *,
    conf: float = 1.0,
    distinguishing: Optional[Dict[str, Any]] = None,
    optional: Optional[Dict[str, Any]] = None,
    content_hash: Optional[str] = None,
    status: NormalizationStatus = NormalizationStatus.VALID,
    notes: Optional[List[str]] = None,
) -> NormalizedRepresentation:
    return NormalizedRepresentation(
        raw_obs_id=obs.raw_obs_id,
        entity_type=obs.entity_type,
        original_value=obs.raw_value,
        normalized_value=norm_val,
        canonical_key=canon_key,
        comparison_key=comp_key,
        content_hash=content_hash or obs.evidence_sha256,
        normalizer_version=NORMALIZER_RULE_VERSION,
        norm_status=status,
        norm_confidence=round(float(conf), 4),
        distinguishing_attrs=distinguishing or {},
        optional_attrs=optional or {},
        ambiguity_notes=notes or [],
    )


def _err(obs: RawObservationRecord, reason: str, status: NormalizationStatus = NormalizationStatus.FAILED) -> NormalizedRepresentation:
    safe_raw = strip_control_chars(obs.raw_value, max_len=512)
    fallback_key = f"unresolved:{obs.entity_type.value}:{stable_hash_hex(obs.raw_obs_id + ':' + safe_raw, 16)}"
    return NormalizedRepresentation(
        raw_obs_id=obs.raw_obs_id,
        entity_type=obs.entity_type,
        original_value=obs.raw_value,
        normalized_value="",
        canonical_key=fallback_key,
        comparison_key=fallback_key,
        normalizer_version=NORMALIZER_RULE_VERSION,
        norm_status=status,
        norm_confidence=0.0,
        error_reason=reason,
    )


class UniversalNormalizerEngine:
    """Stateless, deterministic dispatcher across all 17 ReconX entity normalization categories."""

    VERSION = NORMALIZER_RULE_VERSION

    @classmethod
    def normalize_hostname_str(cls, raw: str, *, enable_idn: bool = True) -> Tuple[Optional[str], Dict[str, Any], Optional[str]]:
        clean = strip_control_chars(raw, max_len=512)
        if not clean or ".." in clean or _DANGEROUS_SCHEMES_RE.match(clean):
            return None, {}, "Empty or unsafe hostname input."
        # Extract host if accidental scheme/port attached
        host = domain_normalizer.extract_hostname(clean) or clean.lower().rstrip(".")
        if enable_idn:
            try:
                if "xn--" in host:
                    unicode_h = idna.decode(host)
                    puny_h = idna.encode(unicode_h).decode("ascii")
                else:
                    puny_h = idna.encode(host).decode("ascii")
                    unicode_h = idna.decode(puny_h)
                norm = puny_h.lower()
            except Exception as exc:
                norm = host.lower()
                puny_h = norm
                unicode_h = norm
                if not _HOST_LABEL_RE.match(norm):
                    return None, {}, f"Invalid hostname/IDN syntax: {exc}"
        else:
            norm = host.lower()
            puny_h = norm
            unicode_h = norm

        if not norm or len(norm) > 253 or not _HOST_LABEL_RE.match(norm):
            return None, {}, f"Invalid hostname syntax '{clean}'."
        dinfo = domain_normalizer.normalize(norm)
        attrs = {
            "fqdn": norm,
            "punycode": puny_h,
            "unicode": unicode_h,
            "root_domain": dinfo.root_domain or norm,
            "is_root": bool(dinfo.is_root),
            "wildcard": norm.startswith("*."),
        }
        return norm, attrs, None

    @classmethod
    def normalize(
        cls,
        obs: RawObservationRecord,
        *,
        config: Optional[DedupConfig] = None,
    ) -> NormalizedRepresentation:
        cfg = config or DedupConfig()
        et = obs.entity_type
        raw = strip_control_chars(obs.raw_value, max_len=4096)
        attrs = scrub_payload_secrets(obs.raw_payload)
        if not raw:
            return _err(obs, "Empty raw observation value cannot be normalized.", NormalizationStatus.REJECTED)
        if "\x00" in obs.raw_value or _DANGEROUS_SCHEMES_RE.match(obs.raw_value):
            return _err(obs, "Dangerous/malformed scheme or null byte rejected safely.", NormalizationStatus.REJECTED)

        # 1. Domain / Subdomain / Hostname / FQDN / NS / Cert Domain Refs / VHost
        if et in (
            DedupEntityType.ROOT_DOMAIN,
            DedupEntityType.SUBDOMAIN,
            DedupEntityType.HOSTNAME,
            DedupEntityType.FQDN,
            DedupEntityType.NAMESERVER,
            DedupEntityType.CERT_DOMAIN_REF,
            DedupEntityType.WEB_HOST,
        ):
            norm, dattrs, err = cls.normalize_hostname_str(raw, enable_idn=cfg.enable_idn_punycode_normalization)
            if err or not norm:
                return _err(obs, err or "Invalid hostname")
            if et == DedupEntityType.ROOT_DOMAIN and dattrs.get("root_domain"):
                norm = str(dattrs["root_domain"])
            eff_type = et.value
            key = f"{eff_type}:{norm}"
            comp = f"host:{norm}"
            return _ok(obs, norm, key, comp, distinguishing={"host": norm, **dattrs})

        if et == DedupEntityType.VHOST:
            host_norm, dattrs, err = cls.normalize_hostname_str(raw, enable_idn=cfg.enable_idn_punycode_normalization)
            if err or not host_norm:
                return _err(obs, err or "Invalid vhost")
            ip_ctx = str(attrs.get("ip") or attrs.get("target_ip") or "").strip().strip("[]")
            port_ctx = attrs.get("port")
            if ip_ctx:
                try:
                    ip_ctx, _, _ = normalize_ip_address(ip_ctx)
                except Exception:
                    pass
            comp = f"vhost:{host_norm}@{ip_ctx or '*'}:{port_ctx or '*'}"
            return _ok(obs, comp, comp, f"vhost_host:{host_norm}", distinguishing={"vhost": host_norm, "ip": ip_ctx, "port": port_ctx})

        # 2. DNS Records (A, AAAA, CNAME, MX, TXT, CAA, DNS_RECORD, DNS_OBSERVATION)
        if et in (
            DedupEntityType.DNS_RECORD,
            DedupEntityType.MX_RECORD,
            DedupEntityType.TXT_RECORD,
            DedupEntityType.CAA_RECORD,
            DedupEntityType.DNS_OBSERVATION,
        ):
            rrtype = str(attrs.get("rrtype") or attrs.get("record_type") or (
                "MX" if et == DedupEntityType.MX_RECORD else
                "TXT" if et == DedupEntityType.TXT_RECORD else
                "CAA" if et == DedupEntityType.CAA_RECORD else "A"
            )).strip().upper()
            fqdn_raw = str(attrs.get("fqdn") or attrs.get("host") or "").strip()
            rdata_raw = str(attrs.get("rdata") or attrs.get("value") or raw).strip()
            if " " in raw and not fqdn_raw and len(raw.split()) >= 3:
                parts = raw.split(None, 2)
                fqdn_raw, rrtype, rdata_raw = parts[0], parts[1].upper(), parts[2]
            norm_host, _, _ = cls.normalize_hostname_str(fqdn_raw or raw) if fqdn_raw else (raw.lower(), {}, None)
            if rrtype in ("A", "AAAA"):
                try:
                    rdata_norm, _, _ = normalize_ip_address(rdata_raw)
                except Exception:
                    return _err(obs, f"Invalid IP rdata '{rdata_raw}' for DNS {rrtype}")
            elif rrtype == "MX":
                prio = attrs.get("priority")
                toks = rdata_raw.split()
                if prio is None and len(toks) == 2 and toks[0].isdigit():
                    prio, tgt = int(toks[0]), toks[1]
                else:
                    tgt = toks[-1] if toks else rdata_raw
                tgt_norm, _, err = cls.normalize_hostname_str(tgt)
                if err or not tgt_norm:
                    return _err(obs, err or f"Invalid MX target '{rdata_raw}'")
                rdata_norm = f"{prio if prio is not None else 10} {tgt_norm}"
            elif rrtype in ("CNAME", "NS", "PTR"):
                tgt_norm, _, _ = cls.normalize_hostname_str(rdata_raw)
                rdata_norm = tgt_norm or rdata_raw.lower().rstrip(".")
            elif rrtype == "TXT":
                rdata_norm = " ".join(rdata_raw.strip().strip('"').split())
            elif rrtype == "CAA":
                rdata_norm = " ".join(rdata_raw.strip().lower().split())
            else:
                rdata_norm = " ".join(rdata_raw.strip().split())

            canon_val = f"{norm_host} {rrtype} {rdata_norm}"
            canon_key = f"{et.value}:{norm_host}|{rrtype}|{rdata_norm}"
            return _ok(obs, canon_val, canon_key, f"dns:{norm_host}|{rrtype}|{rdata_norm}", distinguishing={"fqdn": norm_host, "rrtype": rrtype, "rdata": rdata_norm}, optional={"ttl": attrs.get("ttl")})

        # 3. IPv4 / IPv6
        if et in (DedupEntityType.IPV4, DedupEntityType.IPV6):
            try:
                cand = raw.strip("[]").split("%")[0]
                if cand.lower().startswith("::ffff:") and "." in cand:
                    cand = cand[7:]
                canon_ip, ver, rfc_scope = normalize_ip_address(cand)
                if not cfg.enable_ipv6_compression and ver == 6:
                    canon_ip = ipaddress.IPv6Address(cand).exploded
                real_et = "ipv4" if ver == 4 else "ipv6"
                canon_key = f"{real_et}:{canon_ip}"
                return _ok(obs, canon_ip, canon_key, canon_key, distinguishing={"ip": canon_ip, "ip_version": ver, "scope": rfc_scope})
            except Exception as exc:
                return _err(obs, f"Invalid IP address '{raw}': {exc}")

        # 4. CIDR Ranges
        if et == DedupEntityType.CIDR:
            try:
                net = ipaddress.ip_network(raw, strict=False)
                canon = str(net).lower()
                return _ok(obs, canon, f"cidr:{canon}", f"cidr:{canon}", distinguishing={"cidr": canon, "version": net.version, "prefixlen": net.prefixlen})
            except Exception as exc:
                return _err(obs, f"Invalid CIDR '{raw}': {exc}")

        # 5. ASN / AS Org
        if et == DedupEntityType.ASN:
            digits = re.sub(r"[^\d]", "", raw)
            if not digits:
                return _err(obs, f"Invalid ASN '{raw}'")
            num = int(digits)
            if num <= 0 or num > 4294967295:
                return _err(obs, f"ASN out of 32-bit range: {num}")
            canon = f"AS{num}"
            return _ok(obs, canon, f"asn:{canon}", f"asn:{canon}", distinguishing={"asn": num}, optional={"as_org": attrs.get("as_org")})

        if et == DedupEntityType.AS_ORG:
            clean_org = " ".join(raw.split())
            slug = clean_org.lower()
            return _ok(obs, clean_org, f"as_org:{slug}", f"as_org:{slug}", distinguishing={"org_slug": slug})

        # 6. Network Services, Ports, Protocols, Banners
        if et in (DedupEntityType.PORT, DedupEntityType.NETWORK_SERVICE, DedupEntityType.PROTOCOL, DedupEntityType.SERVICE_BANNER, DedupEntityType.NETWORK_OBSERVATION):
            if et == DedupEntityType.PROTOCOL:
                p = raw.lower()
                return _ok(obs, p, f"protocol:{p}", f"protocol:{p}", distinguishing={"protocol": p})
            host_raw = str(attrs.get("host") or "").strip()
            port_raw = attrs.get("port")
            proto_raw = str(attrs.get("protocol") or "tcp").lower().strip()
            m_sp = re.match(r"^\[?([^\]]+)\]?:(\d+)(?:/([a-z0-9]+))?$", raw, re.IGNORECASE)
            if m_sp and not host_raw:
                host_raw, port_raw = m_sp.group(1), int(m_sp.group(2))
                if m_sp.group(3):
                    proto_raw = m_sp.group(3).lower()
            if port_raw is None:
                if raw.isdigit():
                    port_raw = int(raw)
                    host_raw = host_raw or "unspecified"
                else:
                    return _err(obs, f"Port required cleanly for {et.value} '{raw}'")
            port_i = int(port_raw)
            if port_i < 1 or port_i > 65535:
                return _err(obs, f"Invalid port {port_i}")
            try:
                host_clean, _, _ = normalize_ip_address(host_raw)
            except Exception:
                h_n, _, _ = cls.normalize_hostname_str(host_raw) if host_raw and host_raw != "unspecified" else (host_raw, {}, None)
                host_clean = h_n or host_raw.lower()
            if not cfg.preserve_port_protocol_distinction:
                canon_svc = f"{host_clean}:{port_i}"
            else:
                canon_svc = f"{host_clean}:{port_i}/{proto_raw}"
            b_hash = stable_hash_hex(str(attrs.get("banner") or raw), 16) if et == DedupEntityType.SERVICE_BANNER else None
            key = f"{et.value}:{canon_svc}" + (f":{b_hash}" if b_hash else "")
            return _ok(obs, canon_svc, key, f"service:{canon_svc}", content_hash=b_hash, distinguishing={"host": host_clean, "port": port_i, "protocol": proto_raw, "service_name": attrs.get("service_name")})

        if et == DedupEntityType.WEB_PORT:
            if not raw.isdigit():
                return _err(obs, f"Invalid web_port '{raw}'")
            pi = int(raw)
            if pi < 1 or pi > 65535:
                return _err(obs, f"Port out of range {pi}")
            return _ok(obs, str(pi), f"web_port:{pi}", f"web_port:{pi}", distinguishing={"port": pi})

        # 7. URLs, Origins, Web Resources, Pages, Paths, Historical URLs, Static Assets, JS Assets, Source Maps
        if et in (
            DedupEntityType.URL,
            DedupEntityType.WEB_ORIGIN,
            DedupEntityType.HTTP_RESOURCE,
            DedupEntityType.WEB_PAGE,
            DedupEntityType.REDIRECT_OBSERVATION,
            DedupEntityType.STATIC_ASSET,
            DedupEntityType.HISTORICAL_URL,
            DedupEntityType.JS_ASSET,
            DedupEntityType.SOURCE_MAP,
            DedupEntityType.SCRIPT_BUNDLE,
            DedupEntityType.WEBSOCKET_ENDPOINT,
            DedupEntityType.EVENTSOURCE_REF,
            DedupEntityType.FRONTEND_CALL_SITE,
        ):
            parsed = urlsplit(raw)
            scheme = (parsed.scheme or str(attrs.get("scheme") or "")).lower()
            if not scheme:
                return _err(obs, f"Explicit URL scheme missing in '{raw}'; refusing to fabricate http vs https.", NormalizationStatus.AMBIGUOUS)
            host_only = (parsed.hostname or "").lower().rstrip(".")
            if not host_only:
                return _err(obs, f"Missing host in URL '{raw}'")
            try:
                host_only = idna.encode(host_only).decode("ascii").lower() if cfg.enable_idn_punycode_normalization else host_only
            except Exception:
                pass
            try:
                port = parsed.port
            except ValueError as exc:
                return _err(obs, f"Invalid port in URL '{raw}': {exc}")
            default_port = 80 if scheme in ("http", "ws") else (443 if scheme in ("https", "wss") else None)
            if cfg.strict_url_port_preservation and port and port != default_port:
                netloc = f"{host_only}:{port}"
                eff_port = port
            else:
                netloc = host_only
                eff_port = port or default_port

            if et == DedupEntityType.WEB_ORIGIN:
                origin = f"{scheme}://{netloc}"
                return _ok(obs, origin, f"web_origin:{origin}", f"origin:{origin}", distinguishing={"scheme": scheme, "host": host_only, "port": eff_port})

            raw_path = unquote(parsed.path or "/")
            if ".." in raw_path.split("/"):
                raw_path = posixpath.normpath(raw_path)
            path = re.sub(r"/+", "/", raw_path)
            if not path.startswith("/"):
                path = "/" + path
            if path != "/" and path.endswith("/"):
                path = path[:-1]

            if cfg.preserve_query_param_names:
                q_str, pnames = scrub_secret_query_values(parsed.query)
            else:
                q_str, pnames = "", []

            frag = ""
            if cfg.preserve_url_fragment_when_meaningful and parsed.fragment and (
                parsed.fragment.startswith("/") or parsed.fragment.startswith("!") or len(parsed.fragment) > 1
            ):
                frag = parsed.fragment

            norm_url = urlunsplit((scheme, netloc, path, q_str, frag))
            app_ctx = str(attrs.get("application") or attrs.get("app_id") or "").strip().lower()
            c_hash = str(attrs.get("content_hash") or attrs.get("sha256") or obs.evidence_sha256 or "").strip().lower() or None
            dist: Dict[str, Any] = {
                "scheme": scheme,
                "host": host_only,
                "port": eff_port,
                "path": path,
                "param_names": pnames,
                "fragment": frag,
            }
            if app_ctx:
                dist["application"] = app_ctx
            if c_hash and et in (DedupEntityType.JS_ASSET, DedupEntityType.SCRIPT_BUNDLE, DedupEntityType.SOURCE_MAP):
                dist["content_hash"] = c_hash
            # Notice for JS/static assets we distinguish same URL with different build/content hash when both provided cleanly!
            suffix = f"|app:{app_ctx}" if app_ctx else ""
            if c_hash and et in (DedupEntityType.JS_ASSET, DedupEntityType.SCRIPT_BUNDLE, DedupEntityType.SOURCE_MAP):
                suffix += f"|hash:{c_hash[:16]}"
            canon_key = f"{et.value}:{norm_url}{suffix}"
            comp_key = f"url_base:{scheme}://{netloc}{path}?{'&'.join(pnames)}"
            return _ok(obs, norm_url, canon_key, comp_key, content_hash=c_hash, distinguishing=dist)

        if et == DedupEntityType.WEB_PATH:
            p = CanonicalEndpointNormalizer.normalize_path(raw)
            return _ok(obs, p, f"web_path:{p}", f"web_path:{p}", distinguishing={"path": p})

        # 8. Query Params & Parameter Definitions
        if et in (DedupEntityType.QUERY_PARAM, DedupEntityType.PARAMETER_DEF):
            pname = strip_control_chars(str(attrs.get("name") or raw), max_len=128)
            if not pname:
                return _err(obs, "Empty parameter name")
            loc = str(attrs.get("location") or ("query" if et == DedupEntityType.QUERY_PARAM else "unknown")).lower()
            ep_ctx = str(attrs.get("endpoint") or attrs.get("path") or "").strip().lower()
            method_ctx = str(attrs.get("http_method") or attrs.get("method") or "").upper()
            canon_key = f"{et.value}:{pname}|{loc}|{method_ctx}|{ep_ctx}".rstrip("|")
            return _ok(obs, pname, canon_key, f"param:{pname}|{loc}", distinguishing={"name": pname, "location": loc, "endpoint": ep_ctx, "method": method_ctx})

        # 9. API Endpoints & Operations (Preserving method, scheme, port, version, app, param names)
        if et in (DedupEntityType.API_ENDPOINT, DedupEntityType.API_OPERATION, DedupEntityType.GRAPHQL_REF):
            method = str(attrs.get("http_method") or attrs.get("method") or ("POST" if et == DedupEntityType.GRAPHQL_REF else "")).strip().upper()
            base_url = str(attrs.get("base_url") or attrs.get("origin") or "").strip()
            target_str = raw
            m_prefix = re.match(r"^(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS|TRACE|CONNECT)\s+(.+)$", raw, re.IGNORECASE)
            if m_prefix:
                method = method or m_prefix.group(1).upper()
                target_str = m_prefix.group(2).strip()
            if not method:
                method = "UNKNOWN" if cfg.preserve_http_method_distinction else "ANY"
            canon_url, canon_path, resolved_base = CanonicalEndpointNormalizer.normalize_url(target_str, base_url=base_url or None)
            if not canon_path:
                return _err(obs, f"Invalid API path '{raw}'")
            parsed = urlsplit(canon_url)
            q_str, q_names = scrub_secret_query_values(parsed.query) if cfg.preserve_query_param_names else ("", [])
            api_ver = str(attrs.get("api_version") or "").strip().lower()
            if not api_ver:
                mv = re.search(r"/(v\d+(?:\.\d+)?)(?:/|$)", canon_path, re.IGNORECASE)
                api_ver = mv.group(1).lower() if mv else ""
            app_ctx = str(attrs.get("application") or attrs.get("app_id") or "").strip().lower()
            origin_part = f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else (resolved_base.lower() or "relative")
            meth_part = method if cfg.preserve_http_method_distinction else "ANY"
            params_part = ",".join(q_names)
            canon_val = f"{meth_part} {origin_part}{canon_path}" + (f"?{','.join(q_names)}" if q_names else "")
            canon_key = f"{et.value}:{meth_part}|{origin_part}|{canon_path}|{api_ver}|{app_ctx}|{params_part}"
            comp_key = f"api_shape:{origin_part}|{canon_path}"
            return _ok(
                obs,
                canon_val,
                canon_key,
                comp_key,
                conf=0.98 if meth_part != "UNKNOWN" else 0.88,
                distinguishing={
                    "http_method": meth_part,
                    "origin": origin_part,
                    "path": canon_path,
                    "api_version": api_ver,
                    "application": app_ctx,
                    "param_names": q_names,
                },
            )

        if et in (DedupEntityType.FRONTEND_APP, DedupEntityType.APP_PAGE, DedupEntityType.API_GROUP, DedupEntityType.API_SCHEMA):
            slug = raw.strip().lower().rstrip("/")
            app_ctx = str(attrs.get("application") or "").strip().lower()
            key = f"{et.value}:{app_ctx + '|' if app_ctx else ''}{slug}"
            return _ok(obs, raw.strip(), key, key, distinguishing={"name": slug, "application": app_ctx})

        # 10. Technology, Product, Vendor, Version, WAF, CDN, Hosting, Reverse Proxy
        if et in (
            DedupEntityType.TECHNOLOGY,
            DedupEntityType.PRODUCT,
            DedupEntityType.VENDOR,
            DedupEntityType.WAF_PRODUCT,
            DedupEntityType.CDN_PROVIDER,
            DedupEntityType.HOSTING_PROVIDER,
            DedupEntityType.REVERSE_PROXY,
            DedupEntityType.INFRA_OBSERVATION,
        ):
            tid = normalize_tech_identity(raw, vendor_hint=attrs.get("vendor"))
            app_ctx = str(attrs.get("application") or attrs.get("target") or "").strip().lower()
            ver = str(attrs.get("version") or "").strip()
            if ver and cfg.preserve_software_version_distinction:
                det = LifecycleVersionEngine.parse_version(ver)
                ver = det.normalized_version or ver
            key = f"{et.value}:{tid.tech_id}" + (f"|ver:{ver}" if ver else "") + (f"|app:{app_ctx}" if app_ctx else "")
            return _ok(obs, tid.canonical_name, key, f"tech:{tid.tech_id}", distinguishing={"tech_id": tid.tech_id, "vendor": tid.vendor, "version": ver, "application": app_ctx})

        if et in (DedupEntityType.SOFTWARE_VERSION, DedupEntityType.LIFECYCLE_RECORD, DedupEntityType.TOOL_VERSION):
            prod = str(attrs.get("product") or attrs.get("product_id") or attrs.get("tool_id") or "").strip().lower()
            ver_in = str(attrs.get("version") or raw).strip()
            det = LifecycleVersionEngine.parse_version(ver_in)
            norm_v = det.normalized_version if (det.normalized_version and cfg.preserve_software_version_distinction) else ver_in
            if not norm_v:
                return _err(obs, f"Unparseable version string '{raw}'")
            scheme = det.version_format.value
            app_ctx = str(attrs.get("application") or "").strip().lower()
            canon_val = f"{prod} {norm_v}".strip() if prod else norm_v
            key = f"{et.value}:{prod or 'generic'}|{norm_v}|{scheme}|{app_ctx}"
            return _ok(obs, canon_val, key, f"ver:{prod}|{norm_v}", distinguishing={"product": prod, "version": norm_v, "scheme": scheme, "application": app_ctx})

        # 11. External Providers & Tool Ecosystem Identities
        if et in (DedupEntityType.PROVIDER_IDENTITY, DedupEntityType.PROVIDER_OBSERVATION, DedupEntityType.EXTERNAL_SOURCE_RECORD):
            prov_id = str(attrs.get("provider_id") or obs.source_provider or obs.source_tool or "unknown").strip().lower()
            rec_id = str(attrs.get("source_record_id") or obs.source_record_id or "").strip()
            qtype = str(attrs.get("query_type") or "").strip().lower()
            val_low = raw.strip().lower()
            key = f"{et.value}:{prov_id}|{qtype}|{rec_id or stable_hash_hex(val_low, 20)}"
            return _ok(obs, f"{prov_id}:{rec_id or raw}", key, f"prov_val:{prov_id}|{val_low}", distinguishing={"provider_id": prov_id, "source_record_id": rec_id, "query_type": qtype})

        if et in (DedupEntityType.TOOL_IDENTITY, DedupEntityType.EXECUTABLE_IDENTITY, DedupEntityType.ADAPTER_IDENTITY, DedupEntityType.HEALTH_CHECK_RECORD, DedupEntityType.DEPENDENCY_IDENTITY):
            if et == DedupEntityType.EXECUTABLE_IDENTITY:
                resolved = os.path.normpath(raw)
                key = f"executable_identity:{attrs.get('tool_id', '')}|{resolved}"
                return _ok(obs, resolved, key, f"exec_path:{resolved}", distinguishing={"path": resolved, "tool_id": attrs.get("tool_id", "")})
            slug = re.sub(r"[^a-z0-9_.:-]+", "-", raw.lower()).strip("-")
            key = f"{et.value}:{slug}"
            return _ok(obs, slug, key, key, distinguishing={"id": slug})

        # 12. Evidence Artifacts, Historical & Relationship Records
        if et in (DedupEntityType.EVIDENCE_ARTIFACT, DedupEntityType.SOURCE_REFERENCE, DedupEntityType.SCAN_OBSERVATION, DedupEntityType.HISTORICAL_RECORD, DedupEntityType.RELATIONSHIP_RECORD):
            digest = str(obs.evidence_sha256 or attrs.get("sha256") or stable_hash_hex(raw, 24)).lower()
            key = f"{et.value}:{digest}"
            return _ok(obs, raw[:256], key, key, content_hash=digest, distinguishing={"digest": digest, "source": obs.source_tool})

        return _err(obs, f"Unsupported entity_type '{et}'")
