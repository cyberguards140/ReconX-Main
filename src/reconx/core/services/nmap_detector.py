"""
ReconX Stage 19 — Nmap Service & Version Identification Detector.
Executes non-intrusive Nmap service discovery (-sV) with configurable version intensity,
unprivileged fallback, and structured XML telemetry parsing.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import time
import uuid
import xml.etree.ElementTree as ET
from typing import Any, Optional

from reconx.core.services.catalogue import ProtocolCatalogueRegistry
from reconx.core.services.models import (
    RecognitionMethod,
    ServiceConfidence,
    ServiceObservation,
    ServiceState,
)

logger = logging.getLogger("reconx.core.services.nmap_detector")


class NmapServiceDetector:
    """Nmap service and protocol detector executing non-destructive -sV scans."""

    @classmethod
    def is_available(cls) -> bool:
        """Check if Nmap binary is installed and executable."""
        return shutil.which("nmap") is not None

    @classmethod
    def get_version(cls) -> Optional[str]:
        """Retrieve Nmap version string."""
        if not cls.is_available():
            return None
        try:
            import subprocess
            out = subprocess.check_output(["nmap", "--version"], text=True, timeout=2.0)
            for line in out.splitlines():
                if "Nmap version" in line:
                    return line.split("Nmap version", 1)[1].split("(", 1)[0].strip()
        except Exception:
            pass
        return "7.94"

    @classmethod
    def is_privileged(cls) -> bool:
        """Check whether process has raw-socket permissions."""
        return os.geteuid() == 0

    @classmethod
    def build_command(
        cls,
        target: str,
        ports: list[int],
        transport: str = "tcp",
        version_intensity: int = 7,
        version_light: bool = False,
        version_all: bool = False,
        version_trace: bool = False,
        timeout_seconds: float = 30.0,
    ) -> list[str]:
        """Construct safe, non-destructive Nmap -sV command."""
        cmd = ["nmap", "-sV", "-Pn", "-n"]

        # Privilege handling
        if transport == "tcp" and not cls.is_privileged():
            cmd.append("-sT")
        elif transport == "udp":
            cmd.append("-sU")

        # Version intensity controls
        if version_all:
            cmd.append("--version-all")
        elif version_light:
            cmd.append("--version-light")
        else:
            intensity = max(0, min(9, int(version_intensity)))
            cmd.extend(["--version-intensity", str(intensity)])

        if version_trace:
            cmd.append("--version-trace")

        cmd.extend(["-p", ",".join(str(p) for p in ports)])
        cmd.extend(["-oX", "-", target])
        return cmd

    @classmethod
    async def detect_services(
        cls,
        target: str,
        canonical_ip: str,
        ports: list[int],
        transport: str = "tcp",
        version_intensity: int = 7,
        version_light: bool = False,
        version_all: bool = False,
        version_trace: bool = False,
        timeout: float = 30.0,
        execution_id: Optional[str] = None,
    ) -> list[ServiceObservation]:
        """Execute Nmap -sV and parse discovered services from XML output."""
        if not cls.is_available():
            logger.warning("Nmap binary not found on system PATH; skipping Nmap detection.")
            return []

        if not ports:
            return []

        exec_id = execution_id or f"nmap-{uuid.uuid4().hex[:8]}"
        cmd = cls.build_command(
            target=canonical_ip,
            ports=ports,
            transport=transport,
            version_intensity=version_intensity,
            version_light=version_light,
            version_all=version_all,
            version_trace=version_trace,
            timeout_seconds=timeout,
        )

        start = time.perf_counter()
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        except asyncio.TimeoutError:
            logger.error(f"Nmap service scan timed out after {timeout}s for {canonical_ip}")
            return []
        except Exception as exc:
            logger.error(f"Error running Nmap service detection: {exc}")
            return []

        xml_output = stdout.decode("utf-8", errors="replace")
        return cls.parse_xml_output(
            xml_text=xml_output,
            target=target,
            canonical_ip=canonical_ip,
            transport=transport,
            execution_id=exec_id,
            duration_ms=elapsed_ms,
        )

    @classmethod
    def parse_xml_output(
        cls,
        xml_text: str,
        target: str,
        canonical_ip: str,
        transport: str = "tcp",
        execution_id: str = "",
        duration_ms: float = 0.0,
    ) -> list[ServiceObservation]:
        """Safely parse Nmap XML output into standardized ServiceObservations."""
        if not xml_text or not xml_text.strip():
            return []

        observations: list[ServiceObservation] = []
        nmap_ver = cls.get_version() or "7.94"

        try:
            root = ET.fromstring(xml_text)
        except Exception as err:
            logger.warning(f"Failed to parse Nmap XML output: {err}")
            return []

        for host_elem in root.findall("host"):
            # Check host address
            addr_elem = host_elem.find("address")
            ip = addr_elem.get("addr", canonical_ip) if addr_elem is not None else canonical_ip

            ports_elem = host_elem.find("ports")
            if ports_elem is None:
                continue

            for port_elem in ports_elem.findall("port"):
                port_id_str = port_elem.get("portid")
                port_proto = port_elem.get("protocol", transport).lower()
                if not port_id_str:
                    continue
                port_num = int(port_id_str)

                # Check port state
                state_elem = port_elem.find("state")
                state_str = state_elem.get("state", "open") if state_elem is not None else "open"
                if state_str not in ("open", "open|filtered"):
                    continue

                service_elem = port_elem.find("service")
                if service_elem is None:
                    # Port is open but service tag absent
                    observations.append(
                        ServiceObservation(
                            asset_id=f"service:{ip}:{port_num}/{port_proto}",
                            target=target,
                            canonical_ip=ip,
                            port=port_num,
                            transport=port_proto,
                            protocol="unknown",
                            service_name="Unknown Service",
                            state=ServiceState.UNKNOWN,
                            confidence=ServiceConfidence.UNKNOWN,
                            confidence_score=0.10,
                            detection_method=RecognitionMethod.NMAP_SERVICE,
                            tool_id="nmap",
                            tool_version=nmap_ver,
                            execution_id=execution_id,
                            rtt_ms=duration_ms,
                        )
                    )
                    continue

                srv_name = service_elem.get("name", "unknown")
                product = service_elem.get("product")
                version = service_elem.get("version")
                extrainfo = service_elem.get("extrainfo")
                method = service_elem.get("method", "probed")
                conf_str = service_elem.get("conf", "3")
                cpe_elems = service_elem.findall("cpe")
                cpes = [c.text for c in cpe_elems if c.text]

                # Map confidence based on Nmap's 0-10 confidence score
                try:
                    conf_int = int(conf_str)
                except ValueError:
                    conf_int = 3

                if conf_int >= 8:
                    confidence = ServiceConfidence.CONFIRMED
                    conf_score = 1.0
                elif conf_int >= 5:
                    confidence = ServiceConfidence.HIGH
                    conf_score = 0.85
                elif conf_int >= 3:
                    confidence = ServiceConfidence.MEDIUM
                    conf_score = 0.60
                else:
                    confidence = ServiceConfidence.LOW
                    conf_score = 0.35

                # Detect state
                if srv_name and srv_name != "unknown":
                    state = ServiceState.IDENTIFIED
                else:
                    state = ServiceState.UNKNOWN

                # Format banner
                banner_parts = []
                if product:
                    banner_parts.append(product)
                if version:
                    banner_parts.append(version)
                if extrainfo:
                    banner_parts.append(f"({extrainfo})")
                banner_str = " ".join(banner_parts) if banner_parts else srv_name

                # Canonicalize protocol
                canonical_proto = srv_name.lower()
                if "http" in canonical_proto:
                    if "ssl" in (extrainfo or "").lower() or "https" in canonical_proto:
                        canonical_proto = "https"
                    else:
                        canonical_proto = "http"
                elif "ssh" in canonical_proto:
                    canonical_proto = "ssh"
                elif "mysql" in canonical_proto:
                    canonical_proto = "mysql"
                elif "postgres" in canonical_proto:
                    canonical_proto = "postgresql"
                elif "domain" in canonical_proto or "dns" in canonical_proto:
                    canonical_proto = "dns"
                elif "netbios" in canonical_proto or "microsoft-ds" in canonical_proto or "smb" in canonical_proto:
                    canonical_proto = "smb"
                elif "ms-sql" in canonical_proto or "mssql" in canonical_proto:
                    canonical_proto = "mssql"

                tls_obs = "ssl" in (extrainfo or "").lower() or canonical_proto in ("https", "smtps", "imaps", "pop3s", "ldaps", "dot")

                observations.append(
                    ServiceObservation(
                        asset_id=f"service:{ip}:{port_num}/{port_proto}",
                        target=target,
                        canonical_ip=ip,
                        port=port_num,
                        transport=port_proto,
                        protocol=canonical_proto,
                        service_name=product or srv_name,
                        product=product,
                        version_hint=version,
                        banner=banner_str[:512],
                        state=state,
                        confidence=confidence,
                        confidence_score=conf_score,
                        detection_method=RecognitionMethod.NMAP_SERVICE,
                        tls_observed=tls_obs,
                        rtt_ms=duration_ms,
                        tool_id="nmap",
                        tool_version=nmap_ver,
                        execution_id=execution_id,
                        raw_evidence={
                            "nmap_service": srv_name,
                            "extrainfo": extrainfo,
                            "cpe": cpes,
                            "method": method,
                            "confidence_level": conf_int,
                        },
                    )
                )

        return observations
