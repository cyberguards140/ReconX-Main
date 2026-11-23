"""
Universal Result Normalization Engine for ReconX Stage 6.
Converts heterogeneous tool outputs into standardized NormalizedObservation,
Asset, and Finding dictionaries compatible with ReconX database models.
"""

from datetime import datetime, timezone
import logging
import re
from typing import Any
from urllib.parse import urlparse

from reconx.core.execution.parser import UniversalOutputParser

logger = logging.getLogger("reconx.core.execution.normalizer")


class NormalizedObservation:
    """Standardized representation of a single observed telemetry artifact."""

    def __init__(
        self,
        tool_id: str,
        target: str,
        observation_type: str,
        value: str,
        confidence: str = "HIGH",
        metadata: dict[str, Any] | None = None,
        observed_at: datetime | None = None,
    ):
        self.tool_id = tool_id
        self.target = target
        self.observation_type = observation_type
        self.value = value.strip()
        self.confidence = confidence.upper()
        self.metadata = metadata or {}
        self.observed_at = observed_at or datetime.now(timezone.utc)

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool_id": self.tool_id,
            "target": self.target,
            "observation_type": self.observation_type,
            "value": self.value,
            "confidence": self.confidence,
            "metadata": self.metadata,
            "observed_at": self.observed_at.isoformat(),
        }


class ResultNormalizer:
    """Transforms raw tool outputs and parsed records into standard ReconX Assets and Findings."""

    @classmethod
    def normalize_subfinder(cls, raw: str, target: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Normalize Subfinder output (JSONL or plain lines of subdomains)."""
        assets: list[dict[str, Any]] = []
        seen = set()

        # Try JSONL parsing first
        records = UniversalOutputParser.parse_jsonl(raw)
        if records:
            for rec in records:
                host = rec.get("host") or rec.get("subdomain")
                if host and isinstance(host, str):
                    host_clean = host.strip().lower()
                    if host_clean and host_clean not in seen:
                        seen.add(host_clean)
                        assets.append({
                            "asset_type": "subdomain",
                            "value": host_clean,
                            "normalized_value": host_clean,
                            "confidence": "HIGH",
                            "source": "subfinder",
                            "source_type": "TOOL",
                            "metadata": {"sources": rec.get("sources", []), "input": rec.get("input")},
                        })
            return assets, []

        # Plain text line parsing fallback
        lines = UniversalOutputParser.parse_plain_text(raw)
        for line in lines:
            sub = line.strip().lower()
            if sub and "." in sub and sub not in seen:
                seen.add(sub)
                assets.append({
                    "asset_type": "subdomain",
                    "value": sub,
                    "normalized_value": sub,
                    "confidence": "HIGH",
                    "source": "subfinder",
                    "source_type": "TOOL",
                    "metadata": {},
                })
        return assets, []

    @classmethod
    def normalize_dnsx(cls, raw: str, target: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Normalize Dnsx output (JSONL or text records)."""
        assets: list[dict[str, Any]] = []
        seen_assets = set()

        records = UniversalOutputParser.parse_jsonl(raw)
        if records:
            for rec in records:
                host = (rec.get("host") or "").strip().lower()
                if host and host not in seen_assets:
                    seen_assets.add(host)
                    assets.append({
                        "asset_type": "subdomain",
                        "value": host,
                        "normalized_value": host,
                        "confidence": "CONFIRMED",
                        "source": "dnsx",
                        "source_type": "TOOL",
                        "metadata": {
                            "status_code": rec.get("status_code"),
                            "cname": rec.get("cname", []),
                            "a": rec.get("a", []),
                            "aaaa": rec.get("aaaa", []),
                        },
                    })
                # Add IPs
                for ip in rec.get("a", []):
                    ip_str = ip.strip()
                    if ip_str and ip_str not in seen_assets:
                        seen_assets.add(ip_str)
                        assets.append({
                            "asset_type": "ip",
                            "value": ip_str,
                            "normalized_value": ip_str,
                            "confidence": "CONFIRMED",
                            "source": "dnsx",
                            "source_type": "TOOL",
                            "metadata": {"associated_host": host},
                        })
            return assets, []

        lines = UniversalOutputParser.parse_plain_text(raw)
        for line in lines:
            parts = line.split()
            if parts:
                host = parts[0].strip().lower()
                if host and host not in seen_assets:
                    seen_assets.add(host)
                    assets.append({
                        "asset_type": "subdomain",
                        "value": host,
                        "normalized_value": host,
                        "confidence": "CONFIRMED",
                        "source": "dnsx",
                        "source_type": "TOOL",
                        "metadata": {"raw_line": line},
                    })
        return assets, []

    @classmethod
    def normalize_httpx(cls, raw: str, target: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Normalize HTTPX output (JSONL or formatted text)."""
        assets: list[dict[str, Any]] = []
        findings: list[dict[str, Any]] = []
        seen_assets = set()

        records = UniversalOutputParser.parse_jsonl(raw)
        if records:
            for rec in records:
                url = (rec.get("url") or "").strip()
                if not url:
                    continue
                if url not in seen_assets:
                    seen_assets.add(url)
                    assets.append({
                        "asset_type": "url",
                        "value": url,
                        "normalized_value": url.lower(),
                        "confidence": "CONFIRMED",
                        "source": "httpx",
                        "source_type": "TOOL",
                        "metadata": {
                            "title": rec.get("title"),
                            "status_code": rec.get("status_code"),
                            "content_length": rec.get("content_length"),
                            "webserver": rec.get("webserver"),
                            "tech": rec.get("tech", []),
                            "host": rec.get("host"),
                            "port": rec.get("port"),
                        },
                    })

                # If tech stack detected, generate informative finding
                tech_list = rec.get("tech") or []
                if tech_list:
                    findings.append({
                        "title": f"Web Technologies Identified on {url}",
                        "severity": "INFO",
                        "description": f"Identified technologies: {', '.join(tech_list)}",
                        "evidence": f"URL: {url}\nStatus: {rec.get('status_code')}\nTechnologies: {tech_list}",
                        "source": "httpx",
                    })
            return assets, findings

        # Plain lines fallback
        lines = UniversalOutputParser.parse_plain_text(raw)
        for line in lines:
            m = re.search(r"https?://[^\s]+", line)
            if m:
                u = m.group(0).strip()
                if u not in seen_assets:
                    seen_assets.add(u)
                    assets.append({
                        "asset_type": "url",
                        "value": u,
                        "normalized_value": u.lower(),
                        "confidence": "CONFIRMED",
                        "source": "httpx",
                        "source_type": "TOOL",
                        "metadata": {"raw_line": line},
                    })
        return assets, findings

    @classmethod
    def normalize_nmap(cls, raw: str, target: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Normalize Nmap output (XML or plain text greppable output)."""
        assets: list[dict[str, Any]] = []
        findings: list[dict[str, Any]] = []

        xml_records = UniversalOutputParser.parse_xml(raw)
        if xml_records and isinstance(xml_records, list):
            for rec in xml_records:
                ports = rec.get("ports", [])
                for p in ports:
                    if p.get("state") == "open":
                        port_id = p.get("portid")
                        proto = p.get("protocol", "tcp")
                        service_name = p.get("service", "unknown")
                        product = p.get("product", "")
                        version = p.get("version", "")
                        val = f"{target}:{port_id}/{proto}"

                        assets.append({
                            "asset_type": "port",
                            "value": val,
                            "normalized_value": val.lower(),
                            "confidence": "CONFIRMED",
                            "source": "nmap",
                            "source_type": "TOOL",
                            "metadata": {
                                "port": port_id,
                                "protocol": proto,
                                "service": service_name,
                                "product": product,
                                "version": version,
                            },
                        })

                        findings.append({
                            "title": f"Open Port {port_id}/{proto} ({service_name}) on {target}",
                            "severity": "INFO",
                            "description": f"Service {service_name} {product} {version} running on port {port_id}/{proto}",
                            "evidence": f"Host: {target}\nPort: {port_id}/{proto}\nState: open\nService: {service_name}",
                            "source": "nmap",
                        })
            return assets, findings

        # Text fallback regex for open ports: "80/tcp open http"
        for line in raw.splitlines():
            m = re.match(r"^\s*(\d+)/(tcp|udp)\s+open\s+(\S+)", line)
            if m:
                port_num, proto, svc = m.groups()
                val = f"{target}:{port_num}/{proto}"
                assets.append({
                    "asset_type": "port",
                    "value": val,
                    "normalized_value": val.lower(),
                    "confidence": "CONFIRMED",
                    "source": "nmap",
                    "source_type": "TOOL",
                    "metadata": {"port": int(port_num), "protocol": proto, "service": svc},
                })
        return assets, findings

    @classmethod
    def normalize_urls_and_endpoints(
        cls,
        raw: str,
        target: str,
        tool_id: str,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Normalize URL/crawling outputs (ffuf, gau, gobuster, katana)."""
        assets: list[dict[str, Any]] = []
        findings: list[dict[str, Any]] = []
        seen = set()

        # Try JSON / JSONL first
        records = UniversalOutputParser.parse_json(raw)
        if records:
            # Check ffuf JSON format
            for rec in records:
                if "results" in rec and isinstance(rec["results"], list):
                    for r in rec["results"]:
                        u = r.get("url") or f"{target.rstrip('/')}/{r.get('input', {}).get('FUZZ', '')}"
                        if u not in seen:
                            seen.add(u)
                            assets.append({
                                "asset_type": "endpoint",
                                "value": u,
                                "normalized_value": u.lower(),
                                "confidence": "CONFIRMED",
                                "source": tool_id,
                                "source_type": "TOOL",
                                "metadata": {
                                    "status": r.get("status"),
                                    "length": r.get("length"),
                                    "words": r.get("words"),
                                },
                            })
                    return assets, findings

                # Check katana JSONL format {"request": {"endpoint": "..."}} or {"endpoint": "..."}
                ep = rec.get("endpoint") or (rec.get("request", {}).get("endpoint") if isinstance(rec.get("request"), dict) else None)
                if ep and ep not in seen:
                    seen.add(ep)
                    assets.append({
                        "asset_type": "endpoint",
                        "value": ep,
                        "normalized_value": ep.lower(),
                        "confidence": "CONFIRMED",
                        "source": tool_id,
                        "source_type": "TOOL",
                        "metadata": rec,
                    })

        # Plain lines fallback
        lines = UniversalOutputParser.parse_plain_text(raw)
        for line in lines:
            line_str = line.strip()
            # If line is URL
            if line_str.startswith(("http://", "https://")):
                if line_str not in seen:
                    seen.add(line_str)
                    assets.append({
                        "asset_type": "url",
                        "value": line_str,
                        "normalized_value": line_str.lower(),
                        "confidence": "HIGH",
                        "source": tool_id,
                        "source_type": "TOOL",
                        "metadata": {},
                    })
            # Gobuster style: "/admin (Status: 200)"
            elif line_str.startswith("/"):
                parts = line_str.split()
                path = parts[0]
                full_val = f"{target.rstrip('/')}{path}"
                if full_val not in seen:
                    seen.add(full_val)
                    assets.append({
                        "asset_type": "endpoint",
                        "value": full_val,
                        "normalized_value": full_val.lower(),
                        "confidence": "HIGH",
                        "source": tool_id,
                        "source_type": "TOOL",
                        "metadata": {"raw_line": line_str},
                    })
        return assets, findings

    @classmethod
    def normalize_generic(
        cls,
        raw: str,
        target: str,
        tool_id: str,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Generic normalization fallback attempting domain, URL, IP, or line detection."""
        lines = UniversalOutputParser.parse_plain_text(raw)
        assets: list[dict[str, Any]] = []
        seen = set()

        for line in lines:
            val = line.strip()
            if not val or val in seen:
                continue
            seen.add(val)
            # Heuristic asset type
            if val.startswith(("http://", "https://")):
                asset_type = "url"
            elif re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", val):
                asset_type = "ip"
            elif "." in val and not re.search(r"\s", val):
                asset_type = "subdomain"
            else:
                asset_type = "generic_observation"

            assets.append({
                "asset_type": asset_type,
                "value": val,
                "normalized_value": val.lower(),
                "confidence": "MEDIUM",
                "source": tool_id,
                "source_type": "TOOL",
                "metadata": {},
            })
        return assets, []

    @classmethod
    def normalize(
        cls,
        tool_id: str,
        raw_output: str,
        target: str,
        exit_code: int = 0,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Dispatch normalization to the appropriate tool normalizer."""
        tid = tool_id.lower()
        if tid == "subfinder":
            return cls.normalize_subfinder(raw_output, target)
        elif tid == "dnsx":
            return cls.normalize_dnsx(raw_output, target)
        elif tid == "httpx":
            return cls.normalize_httpx(raw_output, target)
        elif tid == "nmap":
            return cls.normalize_nmap(raw_output, target)
        elif tid in ("gobuster", "ffuf", "gau", "katana", "waybackurls"):
            return cls.normalize_urls_and_endpoints(raw_output, target, tid)
        else:
            return cls.normalize_generic(raw_output, target, tid)
