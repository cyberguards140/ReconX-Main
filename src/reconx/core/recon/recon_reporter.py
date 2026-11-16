"""ReconX Comprehensive Reconnaissance Reporting Subsystem.

Generates structured reconnaissance and enumeration intelligence reports in
JSON, Markdown, CSV, and HTML formats. Strictly excludes vulnerability scoring
and exploit material, focusing entirely on technical asset intelligence.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from typing import Any


class ReconnaissanceReportGenerator:
    """Compiles multi-domain reconnaissance findings into comprehensive researcher reports."""

    @classmethod
    def generate_json_report(cls, data: dict[str, Any]) -> str:
        """Generate structured JSON report representation."""
        report_payload = {
            "report_type": "RECONX_RECONNAISSANCE_INTELLIGENCE_REPORT",
            "version": "3.0.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "target": data.get("target"),
            "project_id": data.get("project_id"),
            "summary": {
                "subdomains_count": len(data.get("subdomains", [])),
                "ips_count": len(data.get("ips", [])),
                "dns_records_count": len(data.get("dns_records", [])),
                "open_ports_count": len(data.get("ports", [])),
                "web_endpoints_count": len(data.get("endpoints", [])),
                "technologies_count": len(data.get("technologies", [])),
                "javascript_assets_count": len(data.get("javascript_assets", [])),
                "fuzzing_discoveries_count": len(data.get("fuzzing_discoveries", [])),
            },
            "domain_intelligence": {
                "subdomains": data.get("subdomains", []),
                "dns_records": data.get("dns_records", []),
                "ip_addresses": data.get("ips", []),
                "asn_information": data.get("asn_info", []),
            },
            "network_enumeration": {
                "ports": data.get("ports", []),
                "services": data.get("services", []),
                "tls_certificates": data.get("tls_info", []),
            },
            "web_enumeration": {
                "technologies": data.get("technologies", []),
                "web_origins": data.get("web_origins", []),
                "cookies": data.get("cookies", []),
                "security_headers": data.get("security_headers", {}),
                "robots_paths": data.get("robots_paths", []),
            },
            "crawling_and_endpoints": {
                "endpoints": data.get("endpoints", []),
                "forms": data.get("forms", []),
                "parameters": data.get("parameters", []),
            },
            "javascript_intelligence": data.get("javascript_assets", []),
            "content_fuzzing": data.get("fuzzing_discoveries", []),
            "historical_deltas": data.get("historical_deltas", {}),
        }
        return json.dumps(report_payload, indent=2)

    @classmethod
    def generate_markdown_report(cls, data: dict[str, Any]) -> str:
        """Generate executive Markdown reconnaissance dossier."""
        target = data.get("target", "Target")
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        subdomains = data.get("subdomains", [])
        ips = data.get("ips", [])
        ports = data.get("ports", [])
        endpoints = data.get("endpoints", [])
        technologies = data.get("technologies", [])
        js_assets = data.get("javascript_assets", [])
        fuzz_disc = data.get("fuzzing_discoveries", [])

        md = f"""# RECONX — RECONNAISSANCE INTELLIGENCE REPORT

**Target:** `{target}`  
**Project ID:** `{data.get('project_id', 'N/A')}`  
**Report Generated:** {now}  
**Platform:** ReconX (Local-First Reconnaissance & Enumeration Platform)  

---

## 1. RECONNAISSANCE EXECUTIVE SUMMARY

| Metric | Discovered Count |
| :--- | :--- |
| **Subdomains & Hosts** | {len(subdomains)} |
| **IP Addresses & CIDRs** | {len(ips)} |
| **Active Ports & Services** | {len(ports)} |
| **Web Endpoints & Routes** | {len(endpoints)} |
| **Identified Technologies** | {len(technologies)} |
| **JavaScript Bundles** | {len(js_assets)} |
| **Fuzzing Discoveries** | {len(fuzz_disc)} |

---

## 2. DOMAIN & INFRASTRUCTURE INTELLIGENCE

### Discovered Subdomains & Hosts:
"""
        if subdomains:
            for s in subdomains[:50]:
                val = s if isinstance(s, str) else s.get("value", "")
                md += f"- `{val}`\n"
        else:
            md += "_No subdomains recorded._\n"

        md += "\n### IP Addresses & Infrastructure:\n"
        if ips:
            for ip in ips[:30]:
                val = ip if isinstance(ip, str) else ip.get("value", "")
                md += f"- `{val}`\n"
        else:
            md += "_No IP addresses recorded._\n"

        md += "\n---\n\n## 3. NETWORK & SERVICE TOPOLOGY\n\n"
        if ports:
            md += "| Port / Protocol | State | Inferred Service | Banner |\n| :--- | :--- | :--- | :--- |\n"
            for p in ports[:40]:
                port_num = p.get("port", "")
                proto = p.get("protocol", "tcp")
                state = p.get("state", "open")
                serv = p.get("service", "unknown")
                banner = (p.get("banner") or "").replace("\n", " ")[:64]
                md += f"| `{port_num}/{proto}` | {state} | {serv} | `{banner}` |\n"
        else:
            md += "_No open network services observed._\n"

        md += "\n---\n\n## 4. HTTP & WEB TECHNOLOGY STACK\n\n"
        if technologies:
            md += "| Component / Technology | Category | Confidence | Evidence |\n| :--- | :--- | :--- | :--- |\n"
            for t in technologies:
                name = t.get("name") or t.get("technology") or ""
                cat = t.get("category", "General")
                conf = t.get("confidence", "HIGH")
                ev = t.get("evidence", "Signature")
                md += f"| **{name}** | {cat} | {conf} | `{ev}` |\n"
        else:
            md += "_No software technologies fingerprinted._\n"

        md += "\n---\n\n## 5. WEB ENDPOINTS & DISCOVERED API ROUTES\n\n"
        if endpoints:
            md += "| Method | URL / Path | Parameters |\n| :--- | :--- | :--- |\n"
            for ep in endpoints[:60]:
                m = ep.get("method", "GET")
                u = ep.get("path") or ep.get("url") or ""
                params = ", ".join(ep.get("parameters", [])) or "None"
                md += f"| `{m}` | `{u}` | `{params}` |\n"
        else:
            md += "_No web application endpoints cataloged._\n"

        md += "\n---\n\n## 6. JAVASCRIPT INTELLIGENCE (STATIC OBSERVATIONS)\n\n"
        if js_assets:
            for ja in js_assets[:10]:
                u = ja.get("script_url", "")
                sm = "Yes" if ja.get("has_source_map") else "No"
                routes = ja.get("extracted_endpoints", [])[:5]
                md += f"- **Script:** `{u}` (Source Map: {sm})\n"
                if routes:
                    md += f"  - Discovered Route Strings: `{'`, `'.join(routes)}`\n"
        else:
            md += "_No client-side JavaScript assets analyzed._\n"

        md += "\n---\n\n## 7. CONTENT FUZZING DISCOVERIES\n\n"
        if fuzz_disc:
            md += "| Mode | Discovered Path | Status Code | Size (Bytes) |\n| :--- | :--- | :--- | :--- |\n"
            for fd in fuzz_disc[:40]:
                mode = fd.get("mode", "DIR")
                u = fd.get("url") or fd.get("word") or ""
                st = fd.get("status_code", 200)
                sz = fd.get("content_length", 0)
                md += f"| {mode} | `{u}` | `{st}` | {sz} |\n"
        else:
            md += "_No content fuzzing discoveries recorded._\n"

        md += "\n---\n\n_Report compiled natively by ReconX. Zero vulnerability assumptions or exploit advice included._\n"
        return md

    @classmethod
    def generate_csv_report(cls, data: dict[str, Any]) -> str:
        """Generate flat CSV inventory of all discovered assets."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Category", "Entity Type", "Canonical Value", "Details", "Confidence", "Timestamp"])

        for s in data.get("subdomains", []):
            val = s if isinstance(s, str) else s.get("value", "")
            writer.writerow(["Infrastructure", "Subdomain", val, "", "HIGH", data.get("timestamp", "")])

        for ip in data.get("ips", []):
            val = ip if isinstance(ip, str) else ip.get("value", "")
            writer.writerow(["Infrastructure", "IP", val, "", "CONFIRMED", data.get("timestamp", "")])

        for p in data.get("ports", []):
            val = f"{p.get('port')}/{p.get('protocol', 'tcp')}"
            det = f"Service: {p.get('service', '')} Banner: {p.get('banner', '')}"
            writer.writerow(["Network", "Port", val, det, "CONFIRMED", data.get("timestamp", "")])

        for t in data.get("technologies", []):
            val = t.get("name") or t.get("technology") or ""
            det = f"Category: {t.get('category', '')}"
            writer.writerow(["Web", "Technology", val, det, t.get("confidence", "HIGH"), data.get("timestamp", "")])

        for ep in data.get("endpoints", []):
            val = ep.get("path") or ep.get("url") or ""
            det = f"Method: {ep.get('method', 'GET')} Params: {','.join(ep.get('parameters', []))}"
            writer.writerow(["Web", "Endpoint", val, det, "CONFIRMED", data.get("timestamp", "")])

        for fd in data.get("fuzzing_discoveries", []):
            val = fd.get("url") or fd.get("word") or ""
            det = f"Status: {fd.get('status_code')} Size: {fd.get('content_length')}"
            writer.writerow(["Fuzzing", fd.get("mode", "DIR"), val, det, "CONFIRMED", data.get("timestamp", "")])

        return output.getvalue()
