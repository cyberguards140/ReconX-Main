import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.intelligence.graph import AttackSurfaceGraph
from reconx.core.intelligence.normalizer import ReconNormalizer

logger = logging.getLogger("reconx.core.intelligence.correlator")


class ReconCorrelator:
    """Evidence-driven correlation engine for cross-tool reconnaissance intelligence."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.graph = AttackSurfaceGraph(session)

    async def ingest_tool_execution(
        self,
        project_id: str,
        tool_id: str,
        target: str,
        stdout: str,
        job_id: str | None = None,
        raw_evidence_ref: str | None = None,
    ) -> dict[str, Any]:
        """Route tool stdout to specialized tool correlators and persist graph intelligence."""
        tool_lower = (tool_id or "").lower().strip()
        stats = {
            "tool_id": tool_lower,
            "target": target,
            "job_id": job_id,
            "domains_correlated": 0,
            "subdomains_correlated": 0,
            "ips_correlated": 0,
            "services_correlated": 0,
            "endpoints_correlated": 0,
            "technologies_correlated": 0,
            "findings_correlated": 0,
            "relationships_created": 0,
        }

        if not stdout:
            return stats

        if tool_lower == "subfinder":
            await self._correlate_subfinder(project_id, target, stdout, job_id, raw_evidence_ref, stats)
        elif tool_lower == "dnsx":
            await self._correlate_dnsx(project_id, target, stdout, job_id, raw_evidence_ref, stats)
        elif tool_lower == "httpx":
            await self._correlate_httpx(project_id, target, stdout, job_id, raw_evidence_ref, stats)
        elif tool_lower == "nmap":
            await self._correlate_nmap(project_id, target, stdout, job_id, raw_evidence_ref, stats)
        elif tool_lower == "katana":
            await self._correlate_katana(project_id, target, stdout, job_id, raw_evidence_ref, stats)
        elif tool_lower == "gobuster":
            await self._correlate_gobuster(project_id, target, stdout, job_id, raw_evidence_ref, stats)
        elif tool_lower == "nuclei":
            await self._correlate_nuclei(project_id, target, stdout, job_id, raw_evidence_ref, stats)
        else:
            # Generic line parser fallback
            await self._correlate_generic(project_id, target, stdout, job_id, raw_evidence_ref, stats)

        await self.session.commit()
        return stats

    # =========================================================================
    # 1. SUBFINDER CORRELATION (Domain -> Subdomain)
    # =========================================================================
    async def _correlate_subfinder(
        self,
        project_id: str,
        target: str,
        stdout: str,
        job_id: str | None,
        raw_evidence_ref: str | None,
        stats: dict[str, Any],
    ) -> None:
        root_domain = ReconNormalizer.extract_root_domain(target)
        if not root_domain:
            return

        # Upsert Root Domain Node
        root_node = await self.graph.upsert_node(
            project_id=project_id,
            canonical_id=f"domain:{root_domain}",
            entity_type="DOMAIN",
            canonical_value=root_domain,
            confidence_level="CONFIRMED",
            confidence_score=1.0,
            metadata={"source_tool": "subfinder", "job_id": job_id},
        )
        stats["domains_correlated"] += 1

        for line in stdout.splitlines():
            clean = line.strip().lower()
            if not clean or clean.startswith("[") or " " in clean:
                continue
            sub = ReconNormalizer.normalize_domain(clean)
            if not sub:
                continue

            # Subdomain Node
            sub_node = await self.graph.upsert_node(
                project_id=project_id,
                canonical_id=f"subdomain:{sub}",
                entity_type="SUBDOMAIN",
                canonical_value=sub,
                confidence_level="HIGH",
                confidence_score=0.9,
                metadata={"source_tool": "subfinder", "job_id": job_id, "root_domain": root_domain},
            )
            stats["subdomains_correlated"] += 1

            # Subdomain -> Domain relationship (PARENT_OF)
            edge = await self.graph.upsert_edge(
                project_id=project_id,
                source_id=root_node.id,
                target_id=sub_node.id,
                relationship_type="PARENT_OF",
                confidence=0.95,
                source_system="subfinder",
                metadata={"reason": "Syntactic suffix match under root domain", "job_id": job_id},
            )
            if edge:
                stats["relationships_created"] += 1

            if raw_evidence_ref:
                await self.graph.link_evidence(
                    project_id=project_id,
                    node_id=sub_node.id,
                    evidence_id=raw_evidence_ref,
                    source_system="subfinder",
                )

    # =========================================================================
    # 2. DNSX CORRELATION (Subdomain -> IP & CNAME)
    # =========================================================================
    async def _correlate_dnsx(
        self,
        project_id: str,
        target: str,
        stdout: str,
        job_id: str | None,
        raw_evidence_ref: str | None,
        stats: dict[str, Any],
    ) -> None:
        for line in stdout.splitlines():
            line_str = line.strip()
            if not line_str or line_str.startswith("[*]"):
                continue

            # Check JSON format
            if line_str.startswith("{") and line_str.endswith("}"):
                try:
                    data = json.loads(line_str)
                    host = data.get("host") or data.get("domain") or target
                    a_records = data.get("a", [])
                    cname_records = data.get("cname", [])
                except Exception:
                    continue
            else:
                # Text format: "api.example.com [93.184.216.34]" or "api.example.com [CNAME] cdn.example.com"
                parts = line_str.split()
                host = parts[0]
                a_records = []
                cname_records = []
                for p in parts[1:]:
                    clean_p = p.strip("[](),")
                    if ReconNormalizer.normalize_ip(clean_p):
                        a_records.append(clean_p)
                    elif "." in clean_p and not clean_p.startswith("-"):
                        cname_records.append(clean_p)

            clean_host = ReconNormalizer.normalize_domain(host)
            if not clean_host:
                continue

            host_node = await self.graph.upsert_node(
                project_id=project_id,
                canonical_id=f"subdomain:{clean_host}",
                entity_type="SUBDOMAIN",
                canonical_value=clean_host,
                confidence_level="CONFIRMED",
                confidence_score=1.0,
                metadata={"source_tool": "dnsx", "job_id": job_id},
            )
            stats["subdomains_correlated"] += 1

            # Correlate A records (RESOLVES_TO)
            for ip in a_records:
                norm_ip = ReconNormalizer.normalize_ip(ip)
                if not norm_ip:
                    continue
                ip_node = await self.graph.upsert_node(
                    project_id=project_id,
                    canonical_id=f"ip:{norm_ip}",
                    entity_type="IP",
                    canonical_value=norm_ip,
                    confidence_level="CONFIRMED",
                    confidence_score=1.0,
                    metadata={"source_tool": "dnsx", "job_id": job_id},
                )
                stats["ips_correlated"] += 1

                edge = await self.graph.upsert_edge(
                    project_id=project_id,
                    source_id=host_node.id,
                    target_id=ip_node.id,
                    relationship_type="RESOLVES_TO",
                    confidence=1.0,
                    source_system="dnsx",
                    metadata={"record_type": "A", "verified_network_fact": True, "job_id": job_id},
                )
                if edge:
                    stats["relationships_created"] += 1

    # =========================================================================
    # 3. HTTPX CORRELATION (Host -> Service -> Tech -> Redirects)
    # =========================================================================
    async def _correlate_httpx(
        self,
        project_id: str,
        target: str,
        stdout: str,
        job_id: str | None,
        raw_evidence_ref: str | None,
        stats: dict[str, Any],
    ) -> None:
        for line in stdout.splitlines():
            line_str = line.strip()
            if not line_str:
                continue

            url = ""
            status_code = None
            title = None
            webserver = None
            techs = []
            final_url = None

            if line_str.startswith("{") and line_str.endswith("}"):
                try:
                    data = json.loads(line_str)
                    url = data.get("url") or ""
                    status_code = data.get("status_code")
                    title = data.get("title")
                    webserver = data.get("webserver")
                    techs = data.get("tech") or data.get("technologies") or []
                    final_url = data.get("final_url")
                except Exception:
                    continue
            else:
                # Text format: "https://api.example.com [200] [Example API] [nginx/1.18.0]"
                parts = line_str.split()
                if parts and (parts[0].startswith("http://") or parts[0].startswith("https://")):
                    url = parts[0]
                    for p in parts[1:]:
                        clean_p = p.strip("[]")
                        if clean_p.isdigit():
                            status_code = int(clean_p)
                        elif "/" in clean_p and not webserver:
                            webserver = clean_p

            if not url:
                continue

            parsed_ep = ReconNormalizer.parse_endpoint(url)
            host = parsed_ep["hostname"]
            port = parsed_ep["port"]
            proto = parsed_ep["scheme"]

            # Host Node
            host_node = await self.graph.upsert_node(
                project_id=project_id,
                canonical_id=f"host:{host}",
                entity_type="HOST",
                canonical_value=host,
                confidence_level="CONFIRMED",
                confidence_score=1.0,
                metadata={"source_tool": "httpx", "job_id": job_id},
            )

            # Service Node
            service_spec = ReconNormalizer.normalize_service(host, port, "tcp", proto)
            service_node = await self.graph.upsert_node(
                project_id=project_id,
                canonical_id=service_spec["canonical_id"],
                entity_type="SERVICE",
                canonical_value=f"{host}:{port}/{proto}",
                confidence_level="CONFIRMED",
                confidence_score=1.0,
                metadata={
                    "port": port,
                    "protocol": "tcp",
                    "service": proto,
                    "webserver": webserver,
                    "title": title,
                    "job_id": job_id,
                },
            )
            stats["services_correlated"] += 1

            # Host -> Service relationship (RUNS_SERVICE)
            edge = await self.graph.upsert_edge(
                project_id=project_id,
                source_id=host_node.id,
                target_id=service_node.id,
                relationship_type="RUNS_SERVICE",
                confidence=1.0,
                source_system="httpx",
                metadata={"status_code": status_code, "job_id": job_id},
            )
            if edge:
                stats["relationships_created"] += 1

            # Technologies Correlation (USES_TECHNOLOGY)
            all_tech_candidates = list(techs)
            if webserver and webserver not in all_tech_candidates:
                all_tech_candidates.append(webserver)

            for raw_tech in all_tech_candidates:
                tech_data = ReconNormalizer.parse_technology(raw_tech)
                tech_name = tech_data["name"]
                tech_ver = tech_data["version"]
                canonical_tech_id = f"tech:{tech_name.lower()}:{tech_ver or 'any'}"

                tech_node = await self.graph.upsert_node(
                    project_id=project_id,
                    canonical_id=canonical_tech_id,
                    entity_type="TECHNOLOGY",
                    canonical_value=f"{tech_name} {tech_ver or ''}".strip(),
                    confidence_level="HIGH",
                    confidence_score=0.85,
                    metadata={"name": tech_name, "version": tech_ver, "job_id": job_id},
                )
                stats["technologies_correlated"] += 1

                tech_edge = await self.graph.upsert_edge(
                    project_id=project_id,
                    source_id=service_node.id,
                    target_id=tech_node.id,
                    relationship_type="USES_TECHNOLOGY",
                    confidence=0.85,
                    source_system="httpx",
                    metadata={"observed_banner": raw_tech, "job_id": job_id},
                )
                if tech_edge:
                    stats["relationships_created"] += 1

            # Redirect Relationship (REDIRECTS_TO)
            if final_url and final_url != url:
                parsed_final = ReconNormalizer.parse_endpoint(final_url)
                final_node = await self.graph.upsert_node(
                    project_id=project_id,
                    canonical_id=f"endpoint:{parsed_final['method']}:{parsed_final['normalized_url']}",
                    entity_type="ENDPOINT",
                    canonical_value=parsed_final["normalized_url"],
                    confidence_level="CONFIRMED",
                    confidence_score=1.0,
                    metadata={"source_tool": "httpx", "job_id": job_id},
                )
                stats["endpoints_correlated"] += 1

                red_edge = await self.graph.upsert_edge(
                    project_id=project_id,
                    source_id=service_node.id,
                    target_id=final_node.id,
                    relationship_type="REDIRECTS_TO",
                    confidence=1.0,
                    source_system="httpx",
                    metadata={"status_code": status_code, "job_id": job_id},
                )
                if red_edge:
                    stats["relationships_created"] += 1

    # =========================================================================
    # 4. NMAP CORRELATION (Host -> Port -> Service)
    # =========================================================================
    async def _correlate_nmap(
        self,
        project_id: str,
        target: str,
        stdout: str,
        job_id: str | None,
        raw_evidence_ref: str | None,
        stats: dict[str, Any],
    ) -> None:
        host = ReconNormalizer.normalize_domain(target) or ReconNormalizer.normalize_ip(target) or target
        host_node = await self.graph.upsert_node(
            project_id=project_id,
            canonical_id=f"host:{host}",
            entity_type="HOST",
            canonical_value=host,
            confidence_level="CONFIRMED",
            confidence_score=1.0,
            metadata={"source_tool": "nmap", "job_id": job_id},
        )

        for line in stdout.splitlines():
            # Match Nmap open port lines e.g. "80/tcp open http Apache httpd 2.4.41"
            m = re.match(r"^(\d+)/(\w+)\s+open\s+([\w\-]+)(?:\s+(.*))?$", line.strip())
            if m:
                port_num = int(m.group(1))
                proto = m.group(2).lower()
                service_name = m.group(3).lower()
                version_banner = m.group(4) or ""

                service_spec = ReconNormalizer.normalize_service(host, port_num, proto, service_name)
                service_node = await self.graph.upsert_node(
                    project_id=project_id,
                    canonical_id=service_spec["canonical_id"],
                    entity_type="SERVICE",
                    canonical_value=f"{host}:{port_num}/{proto}",
                    confidence_level="CONFIRMED",
                    confidence_score=1.0,
                    metadata={
                        "port": port_num,
                        "protocol": proto,
                        "service": service_name,
                        "version_banner": version_banner,
                        "job_id": job_id,
                    },
                )
                stats["services_correlated"] += 1

                edge = await self.graph.upsert_edge(
                    project_id=project_id,
                    source_id=host_node.id,
                    target_id=service_node.id,
                    relationship_type="RUNS_SERVICE",
                    confidence=1.0,
                    source_system="nmap",
                    metadata={"banner": version_banner, "job_id": job_id},
                )
                if edge:
                    stats["relationships_created"] += 1

                if version_banner:
                    tech_data = ReconNormalizer.parse_technology(version_banner)
                    tech_name = tech_data["name"]
                    tech_ver = tech_data["version"]
                    tech_node = await self.graph.upsert_node(
                        project_id=project_id,
                        canonical_id=f"tech:{tech_name.lower()}:{tech_ver or 'any'}",
                        entity_type="TECHNOLOGY",
                        canonical_value=f"{tech_name} {tech_ver or ''}".strip(),
                        confidence_level="HIGH",
                        confidence_score=0.9,
                        metadata={"name": tech_name, "version": tech_ver, "job_id": job_id},
                    )
                    stats["technologies_correlated"] += 1

                    tech_edge = await self.graph.upsert_edge(
                        project_id=project_id,
                        source_id=service_node.id,
                        target_id=tech_node.id,
                        relationship_type="USES_TECHNOLOGY",
                        confidence=0.9,
                        source_system="nmap",
                        metadata={"raw_banner": version_banner, "job_id": job_id},
                    )
                    if tech_edge:
                        stats["relationships_created"] += 1

    # =========================================================================
    # 5. KATANA CORRELATION (Service -> Crawled Endpoints & Parameters)
    # =========================================================================
    async def _correlate_katana(
        self,
        project_id: str,
        target: str,
        stdout: str,
        job_id: str | None,
        raw_evidence_ref: str | None,
        stats: dict[str, Any],
    ) -> None:
        for line in stdout.splitlines():
            line_str = line.strip()
            if not line_str or line_str.startswith("[*]"):
                continue

            url = ""
            method = "GET"
            if line_str.startswith("{") and line_str.endswith("}"):
                try:
                    data = json.loads(line_str)
                    url = data.get("request", {}).get("endpoint") or data.get("url") or ""
                    method = data.get("request", {}).get("method") or "GET"
                except Exception:
                    continue
            else:
                if line_str.startswith("http://") or line_str.startswith("https://"):
                    url = line_str

            if not url:
                continue

            ep_data = ReconNormalizer.parse_endpoint(url, method)
            host = ep_data["hostname"]
            port = ep_data["port"]
            proto = ep_data["scheme"]

            service_spec = ReconNormalizer.normalize_service(host, port, "tcp", proto)
            service_node = await self.graph.upsert_node(
                project_id=project_id,
                canonical_id=service_spec["canonical_id"],
                entity_type="SERVICE",
                canonical_value=f"{host}:{port}/{proto}",
                confidence_level="CONFIRMED",
                confidence_score=1.0,
                metadata={"job_id": job_id},
            )

            ep_node = await self.graph.upsert_node(
                project_id=project_id,
                canonical_id=f"endpoint:{ep_data['method']}:{ep_data['normalized_url']}",
                entity_type="ENDPOINT",
                canonical_value=ep_data["normalized_url"],
                confidence_level="CONFIRMED",
                confidence_score=1.0,
                metadata={
                    "method": ep_data["method"],
                    "path": ep_data["path"],
                    "parameters": ep_data["parameters"],
                    "source_tool": "katana",
                    "job_id": job_id,
                },
            )
            stats["endpoints_correlated"] += 1

            edge = await self.graph.upsert_edge(
                project_id=project_id,
                source_id=service_node.id,
                target_id=ep_node.id,
                relationship_type="EXPOSES",
                confidence=1.0,
                source_system="katana",
                metadata={"discovered_via": "crawling", "job_id": job_id},
            )
            if edge:
                stats["relationships_created"] += 1

    # =========================================================================
    # 6. GOBUSTER CORRELATION (Service -> Fuzzed Endpoints)
    # =========================================================================
    async def _correlate_gobuster(
        self,
        project_id: str,
        target: str,
        stdout: str,
        job_id: str | None,
        raw_evidence_ref: str | None,
        stats: dict[str, Any],
    ) -> None:
        clean_target = ReconNormalizer.normalize_url(target)
        parsed_target = ReconNormalizer.parse_endpoint(clean_target)
        host = parsed_target["hostname"]
        port = parsed_target["port"]
        proto = parsed_target["scheme"]

        service_spec = ReconNormalizer.normalize_service(host, port, "tcp", proto)
        service_node = await self.graph.upsert_node(
            project_id=project_id,
            canonical_id=service_spec["canonical_id"],
            entity_type="SERVICE",
            canonical_value=f"{host}:{port}/{proto}",
            confidence_level="CONFIRMED",
            confidence_score=1.0,
            metadata={"job_id": job_id},
        )

        for line in stdout.splitlines():
            line_str = line.strip()
            # Gobuster text: "/admin (Status: 301) [Size: 178] [--> http://...]"
            m = re.match(r"^(/[^\s]+)\s+\(Status:\s*(\d+)\)", line_str)
            if m:
                path = m.group(1)
                status_code = int(m.group(2))
                full_url = f"{parsed_target['origin']}{path}"
                ep_data = ReconNormalizer.parse_endpoint(full_url, "GET")

                ep_node = await self.graph.upsert_node(
                    project_id=project_id,
                    canonical_id=f"endpoint:GET:{ep_data['normalized_url']}",
                    entity_type="ENDPOINT",
                    canonical_value=ep_data["normalized_url"],
                    confidence_level="CONFIRMED",
                    confidence_score=1.0,
                    metadata={
                        "path": path,
                        "status_code": status_code,
                        "source_tool": "gobuster",
                        "job_id": job_id,
                    },
                )
                stats["endpoints_correlated"] += 1

                edge = await self.graph.upsert_edge(
                    project_id=project_id,
                    source_id=service_node.id,
                    target_id=ep_node.id,
                    relationship_type="EXPOSES",
                    confidence=1.0,
                    source_system="gobuster",
                    metadata={"status_code": status_code, "fuzzing_discovery": True, "job_id": job_id},
                )
                if edge:
                    stats["relationships_created"] += 1

    # =========================================================================
    # 7. NUCLEI CORRELATION (Asset/Endpoint -> Finding -> Evidence)
    # =========================================================================
    async def _correlate_nuclei(
        self,
        project_id: str,
        target: str,
        stdout: str,
        job_id: str | None,
        raw_evidence_ref: str | None,
        stats: dict[str, Any],
    ) -> None:
        for line in stdout.splitlines():
            line_str = line.strip()
            if not line_str:
                continue

            template_id = ""
            name = ""
            severity = "info"
            matched_at = target
            extracted_results = []
            curl_command = ""

            if line_str.startswith("{") and line_str.endswith("}"):
                try:
                    data = json.loads(line_str)
                    template_id = data.get("template-id") or data.get("templateID") or "unknown"
                    info = data.get("info", {})
                    name = info.get("name") or template_id
                    severity = str(info.get("severity") or "info").lower()
                    matched_at = data.get("matched-at") or data.get("host") or target
                    extracted_results = data.get("extracted-results", [])
                    curl_command = data.get("curl-command") or ""
                except Exception:
                    continue
            else:
                # Text e.g. "[cve-2021-41773] [http] [critical] https://example.com/cgi-bin/.%2e/.%2e/etc/passwd"
                m = re.match(r"^\[([^\]]+)\]\s+\[([^\]]+)\]\s+\[([^\]]+)\]\s+([^\s]+)", line_str)
                if m:
                    template_id = m.group(1)
                    name = template_id
                    severity = m.group(3).lower()
                    matched_at = m.group(4)

            if not template_id:
                continue

            fingerprint = ReconNormalizer.generate_finding_fingerprint("nuclei", template_id, severity, matched_at)
            finding_node = await self.graph.upsert_node(
                project_id=project_id,
                canonical_id=f"finding:nuclei:{fingerprint}",
                entity_type="FINDING",
                canonical_value=f"[{severity.upper()}] {name}",
                confidence_level="CONFIRMED",
                confidence_score=1.0,
                metadata={
                    "template_id": template_id,
                    "title": name,
                    "severity": severity,
                    "matched_at": matched_at,
                    "extracted": extracted_results,
                    "curl_command": curl_command,
                    "source_tool": "nuclei",
                    "job_id": job_id,
                },
            )
            stats["findings_correlated"] += 1

            # Connect Finding to Affected Asset / Endpoint
            affected_node = None
            if matched_at.startswith("http://") or matched_at.startswith("https://"):
                ep_data = ReconNormalizer.parse_endpoint(matched_at)
                affected_node = await self.graph.upsert_node(
                    project_id=project_id,
                    canonical_id=f"endpoint:{ep_data['method']}:{ep_data['normalized_url']}",
                    entity_type="ENDPOINT",
                    canonical_value=ep_data["normalized_url"],
                    confidence_level="CONFIRMED",
                    confidence_score=1.0,
                )
            else:
                host = ReconNormalizer.normalize_domain(matched_at) or ReconNormalizer.normalize_ip(matched_at)
                if host:
                    affected_node = await self.graph.upsert_node(
                        project_id=project_id,
                        canonical_id=f"host:{host}",
                        entity_type="HOST",
                        canonical_value=host,
                        confidence_level="CONFIRMED",
                        confidence_score=1.0,
                    )

            if affected_node:
                edge = await self.graph.upsert_edge(
                    project_id=project_id,
                    source_id=affected_node.id,
                    target_id=finding_node.id,
                    relationship_type="AFFECTED_BY",
                    confidence=1.0,
                    source_system="nuclei",
                    metadata={"template_id": template_id, "severity": severity, "job_id": job_id},
                )
                if edge:
                    stats["relationships_created"] += 1

            if curl_command or raw_evidence_ref:
                ev_id = raw_evidence_ref or f"nuclei_proof_{fingerprint}"
                await self.graph.link_evidence(
                    project_id=project_id,
                    node_id=finding_node.id,
                    evidence_id=ev_id,
                    source_system="nuclei",
                    metadata={"curl_command": curl_command},
                )

    # =========================================================================
    # 8. GENERIC FALLBACK CORRELATION
    # =========================================================================
    async def _correlate_generic(
        self,
        project_id: str,
        target: str,
        stdout: str,
        job_id: str | None,
        raw_evidence_ref: str | None,
        stats: dict[str, Any],
    ) -> None:
        """Heuristic parser for tools returning raw lists of domains or IPs."""
        for line in stdout.splitlines():
            item = line.strip()
            if not item or " " in item:
                continue
            if ReconNormalizer.normalize_ip(item):
                ip_node = await self.graph.upsert_node(
                    project_id=project_id,
                    canonical_id=f"ip:{item}",
                    entity_type="IP",
                    canonical_value=item,
                    confidence_level="MEDIUM",
                    confidence_score=0.7,
                    metadata={"job_id": job_id},
                )
                stats["ips_correlated"] += 1
            elif "." in item and not item.startswith("-"):
                dom = ReconNormalizer.normalize_domain(item)
                if dom:
                    sub_node = await self.graph.upsert_node(
                        project_id=project_id,
                        canonical_id=f"subdomain:{dom}",
                        entity_type="SUBDOMAIN",
                        canonical_value=dom,
                        confidence_level="MEDIUM",
                        confidence_score=0.7,
                        metadata={"job_id": job_id},
                    )
                    stats["subdomains_correlated"] += 1
