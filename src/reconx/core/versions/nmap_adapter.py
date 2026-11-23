"""
ReconX Stage 20 — Nmap Service & Version Engine Adapter.
Executes non-intrusive Nmap service/version detection (-sV) with full parameter support,
privilege safety, and XML telemetry parsing into ServiceVersionObservation records.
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

from reconx.core.versions.confidence import VersionConfidenceEvaluator
from reconx.core.versions.models import (
    ServiceVersionObservation,
    VersionConfidence,
    VersionDisclosureState,
)
from reconx.core.versions.normalizer import VersionNormalizer

logger = logging.getLogger("reconx.core.versions.nmap_adapter")


class NmapVersionAdapter:
    """Orchestrates Nmap version detection runs and parses structured XML evidence."""

    @classmethod
    def is_available(cls) -> bool:
        """Check if Nmap binary is installed on system PATH."""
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
        """Check if process has raw-socket permissions."""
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
    ) -> list[str]:
        """Construct Nmap -sV command line arguments."""
        cmd = ["nmap", "-sV", "-Pn", "-n"]

        if transport == "tcp" and not cls.is_privileged():
            cmd.append("-sT")
        elif transport == "udp":
            cmd.append("-sU")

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
    async def detect_versions(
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
    ) -> list[ServiceVersionObservation]:
        """Execute Nmap -sV scan and parse version observations."""
        if not cls.is_available():
            logger.warning("Nmap is not installed on system PATH; skipping Nmap version scan.")
            return []

        if not ports:
            return []

        exec_id = execution_id or f"nmap-ver-{uuid.uuid4().hex[:8]}"
        cmd = cls.build_command(
            target=canonical_ip,
            ports=ports,
            transport=transport,
            version_intensity=version_intensity,
            version_light=version_light,
            version_all=version_all,
            version_trace=version_trace,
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
            logger.error(f"Nmap version scan timed out after {timeout}s for {canonical_ip}")
            return []
        except Exception as exc:
            logger.error(f"Error running Nmap version scan: {exc}")
            return []

        xml_text = stdout.decode("utf-8", errors="replace")
        return cls.parse_xml_output(
            xml_text=xml_text,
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
    ) -> list[ServiceVersionObservation]:
        """Safely parse Nmap XML into ServiceVersionObservation records."""
        if not xml_text or not xml_text.strip():
            return []

        observations: list[ServiceVersionObservation] = []
        nmap_ver = cls.get_version() or "7.94"

        try:
            root = ET.fromstring(xml_text)
        except Exception as err:
            logger.warning(f"Failed to parse Nmap XML version output: {err}")
            return []

        for host_elem in root.findall("host"):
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

                # Check state
                state_elem = port_elem.find("state")
                state_str = state_elem.get("state", "open") if state_elem is not None else "open"
                if state_str not in ("open", "open|filtered"):
                    continue

                service_elem = port_elem.find("service")
                if service_elem is None:
                    continue

                raw_product = service_elem.get("product")
                raw_version = service_elem.get("version")
                raw_extrainfo = service_elem.get("extrainfo")
                srv_name = service_elem.get("name", "unknown")
                cpe_elems = service_elem.findall("cpe")
                cpes = [c.text for c in cpe_elems if c.text]
                ostype = service_elem.get("ostype")

                # Product normalization
                norm_prod, norm_vend = VersionNormalizer.normalize_product(raw_product or srv_name)

                # Version normalization
                norm_ver = None
                if raw_version:
                    norm_ver = VersionNormalizer.normalize_version(raw_version, product_hint=norm_prod)

                # OS hints
                os_hint, os_family = VersionNormalizer.infer_os_from_banner(raw_extrainfo or ostype or "")
                if ostype and not os_hint:
                    os_hint = ostype.title()
                    os_family = "Linux" if "linux" in ostype.lower() else ("Windows" if "windows" in ostype.lower() else "Unix")

                # Version family
                version_family = VersionNormalizer.determine_version_family(norm_prod, norm_ver)

                # Banner text
                banner_parts = []
                if raw_product:
                    banner_parts.append(raw_product)
                if raw_version:
                    banner_parts.append(raw_version)
                if raw_extrainfo:
                    banner_parts.append(f"({raw_extrainfo})")
                banner_str = " ".join(banner_parts) if banner_parts else srv_name

                # Confidence evaluation
                conf_enum, conf_score, disc_state, rationale = VersionConfidenceEvaluator.evaluate(
                    product=norm_prod,
                    version=raw_version,
                    normalized_version=norm_ver,
                    banner=banner_str,
                    detection_method="nmap_sv",
                    is_masked=raw_version is None and raw_product is not None,
                )

                tls_obs = "ssl" in (raw_extrainfo or "").lower() or srv_name.lower() in ("https", "smtps", "imaps", "pop3s")

                observations.append(
                    ServiceVersionObservation(
                        asset_id=f"version:{ip}:{port_num}/{port_proto}",
                        target=target,
                        canonical_ip=ip,
                        port=port_num,
                        transport=port_proto,
                        protocol=srv_name.lower(),
                        service_name=norm_prod,
                        product=norm_prod,
                        vendor=norm_vend,
                        original_version=raw_version,
                        normalized_version=norm_ver,
                        version_family=version_family,
                        os_hint=os_hint,
                        os_family=os_family,
                        banner_raw=banner_str[:1024],
                        disclosure_state=disc_state,
                        confidence=conf_enum,
                        confidence_score=conf_score,
                        confidence_rationale=rationale,
                        detection_method="nmap_sv",
                        tls_observed=tls_obs,
                        rtt_ms=duration_ms,
                        tool_id="nmap",
                        tool_version=nmap_ver,
                        execution_id=execution_id,
                        raw_evidence={
                            "nmap_service": srv_name,
                            "cpe": cpes,
                            "extrainfo": raw_extrainfo,
                            "ostype": ostype,
                        },
                    )
                )

        return observations
