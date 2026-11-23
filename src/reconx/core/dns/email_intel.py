"""
ReconX Stage 12 — MX & Email Infrastructure Intelligence Analyzer.
Inspects MX records, mail server IPs, SPF policies, DMARC configurations,
DKIM selectors, and MTA-STS records with evidence-backed configuration observations.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Sequence

from reconx.core.dns.models import (
    DNSRecordType,
    EmailInfrastructureIntel,
    NormalizedDNSRecord,
)
from reconx.core.dns.parsers import dns_parser

logger = logging.getLogger("reconx.core.dns.email_intel")


class EmailInfrastructureAnalyzer:
    """Collects and correlates email routing records, authentication policies, and security posture."""

    DEFAULT_DKIM_SELECTORS = ["default", "google", "k1", "selector1", "s1", "s2"]

    async def analyze(
        self,
        domain: str,
        nameservers: Sequence[str] | None = None,
        timeout: float = 3.0,
        dkim_selectors: Sequence[str] | None = None,
    ) -> EmailInfrastructureIntel:
        """
        Analyze mail exchange records, SPF, DMARC, DKIM, and MTA-STS configurations for domain.
        """
        clean_d = domain.strip().lower().rstrip(".")
        import dns.asyncresolver
        import dns.resolver

        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = timeout
        resolver.lifetime = timeout
        if nameservers:
            resolver.nameservers = list(nameservers)

        # 1. Query MX records
        mx_records: list[NormalizedDNSRecord] = []
        mail_servers: list[str] = []
        try:
            ans = await resolver.resolve(clean_d, "MX")
            for r in ans:
                rec = dns_parser.parse_rdata(clean_d, clean_d, DNSRecordType.MX, r, ttl=ans.rrset.ttl if ans.rrset else 300)
                mx_records.append(rec)
                pref = rec.parsed_fields.get("preference", 10)
                exch = rec.parsed_fields.get("exchange", "")
                if exch and exch not in mail_servers:
                    mail_servers.append(exch)
        except Exception:
            pass

        # Sort MX records by preference
        mx_records.sort(key=lambda r: r.parsed_fields.get("preference", 999))

        # 2. Resolve mail server IPs
        resolved_mail_ips: dict[str, list[str]] = {}
        for srv in mail_servers:
            srv_clean = srv.rstrip(".")
            ips: list[str] = []
            try:
                a_ans = await resolver.resolve(srv_clean, "A")
                for ip in a_ans:
                    s_ip = str(ip).strip()
                    if s_ip and s_ip not in ips:
                        ips.append(s_ip)
            except Exception:
                pass
            resolved_mail_ips[srv] = ips

        # 3. Query SPF (TXT records on apex)
        spf_record: str | None = None
        spf_mechanisms: list[str] = []
        try:
            txt_ans = await resolver.resolve(clean_d, "TXT")
            for r in txt_ans:
                txt_str = "".join(s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s) for s in getattr(r, "strings", []))
                if txt_str.startswith("v=spf1"):
                    spf_record = txt_str
                    parsed_spf = dns_parser.parse_spf_text(txt_str)
                    spf_mechanisms = parsed_spf.get("mechanisms", [])
                    break
        except Exception:
            pass

        # 4. Query DMARC (_dmarc.<domain>)
        dmarc_record: str | None = None
        dmarc_policy: str | None = None
        dmarc_sub_policy: str | None = None
        dmarc_pct: int | None = None
        dmarc_rua: list[str] = []
        try:
            dmarc_host = f"_dmarc.{clean_d}"
            d_ans = await resolver.resolve(dmarc_host, "TXT")
            for r in d_ans:
                txt_str = "".join(s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s) for s in getattr(r, "strings", []))
                if txt_str.startswith("v=DMARC1"):
                    dmarc_record = txt_str
                    d_parsed = dns_parser.parse_dmarc_text(txt_str)
                    dmarc_policy = d_parsed.get("policy")
                    dmarc_sub_policy = d_parsed.get("subdomain_policy")
                    dmarc_pct = d_parsed.get("percentage")
                    dmarc_rua = d_parsed.get("rua", [])
                    break
        except Exception:
            pass

        # 5. Query DKIM selectors
        selectors = list(dkim_selectors or self.DEFAULT_DKIM_SELECTORS)
        dkim_records: dict[str, str] = {}
        for sel in selectors:
            sel_host = f"{sel}._domainkey.{clean_d}"
            try:
                dkim_ans = await resolver.resolve(sel_host, "TXT")
                for r in dkim_ans:
                    txt_str = "".join(s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s) for s in getattr(r, "strings", []))
                    if "p=" in txt_str or "v=DKIM1" in txt_str:
                        dkim_records[sel] = txt_str
                        break
            except Exception:
                pass

        # 6. Query MTA-STS (_mta-sts.<domain>)
        mta_sts_record: str | None = None
        try:
            mta_host = f"_mta-sts.{clean_d}"
            mta_ans = await resolver.resolve(mta_host, "TXT")
            for r in mta_ans:
                txt_str = "".join(s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s) for s in getattr(r, "strings", []))
                if txt_str.startswith("v=STSv1"):
                    mta_sts_record = txt_str
                    break
        except Exception:
            pass

        # 7. Query TLS-RPT (_smtp._tls.<domain>)
        tls_rpt_record: str | None = None
        try:
            tls_host = f"_smtp._tls.{clean_d}"
            tls_ans = await resolver.resolve(tls_host, "TXT")
            for r in tls_ans:
                txt_str = "".join(s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s) for s in getattr(r, "strings", []))
                if txt_str.startswith("v=TLSRPTv1"):
                    tls_rpt_record = txt_str
                    break
        except Exception:
            pass

        # Evidence-based configuration observations
        observations: list[str] = []
        if not mx_records:
            observations.append("Domain has no published MX records.")
        else:
            observations.append(f"Domain publishes {len(mx_records)} MX mail routing entries.")

        if not spf_record:
            observations.append("No SPF authentication record published on domain apex.")
        else:
            observations.append(f"SPF record published with {len(spf_mechanisms)} mechanisms.")

        if not dmarc_record:
            observations.append("No DMARC policy record published under _dmarc.")
        else:
            observations.append(f"DMARC record published with enforcement policy '{dmarc_policy}'.")

        if dkim_records:
            observations.append(f"Discovered {len(dkim_records)} published DKIM keys under probed selectors.")

        if mta_sts_record:
            observations.append("MTA-STS mail transport security policy published.")

        return EmailInfrastructureIntel(
            domain=clean_d,
            mx_records=mx_records,
            mail_servers=mail_servers,
            resolved_mail_ips=resolved_mail_ips,
            spf_record=spf_record,
            spf_mechanisms=spf_mechanisms,
            dmarc_record=dmarc_record,
            dmarc_policy=dmarc_policy,
            dmarc_subdomain_policy=dmarc_sub_policy,
            dmarc_percentage=dmarc_pct,
            dmarc_rua=dmarc_rua,
            dkim_records=dkim_records,
            mta_sts_record=mta_sts_record,
            tls_rpt_record=tls_rpt_record,
            has_mx=bool(mx_records),
            has_spf=bool(spf_record),
            has_dmarc=bool(dmarc_record),
            has_dkim=bool(dkim_records),
            has_mta_sts=bool(mta_sts_record),
            configuration_observations=observations,
        )


# Global singleton instance
email_infrastructure_analyzer = EmailInfrastructureAnalyzer()
