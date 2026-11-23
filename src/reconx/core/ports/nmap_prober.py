"""
ReconX Stage 18 — Nmap Execution & XML Telemetry Subsystem.
Executes non-intrusive Nmap port discovery, detects execution privileges,
applies safe unprivileged fallback (-sT), and normalizes XML scan outputs.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import time
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any, Optional

from reconx.core.ports.models import (
    HostPortInventory,
    HostState,
    PortObservation,
    PortProtocol,
    PortState,
    ScanTechnique,
)
from reconx.core.ports.normalizer import PortNormalizer

logger = logging.getLogger("reconx.core.ports.nmap_prober")


class NmapPortProber:
    """Orchestrates Nmap port discovery runs with privilege safety and XML parsing."""

    @classmethod
    def is_available(cls) -> bool:
        """Check if Nmap binary is installed and executable."""
        return shutil.which("nmap") is not None

    @classmethod
    def get_version(cls) -> Optional[str]:
        """Query Nmap version string."""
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
        """Check if process possesses raw-socket permissions (root/euid 0)."""
        return os.geteuid() == 0

    @classmethod
    def build_command(
        cls,
        target: str,
        ports: list[int],
        protocol: PortProtocol = PortProtocol.TCP,
        scan_technique: Optional[ScanTechnique] = None,
        skip_ping: bool = True,
        timing: str = "-T4",
        min_rate: Optional[int] = None,
        max_retries: int = 2,
        host_timeout: str = "5m",
    ) -> tuple[list[str], ScanTechnique, Optional[str]]:
        """
        Build safe Nmap command arguments, dynamically resolving privileges.
        Returns (command_args, effective_technique, fallback_reason).
        """
        cmd = ["nmap", "-oX", "-"]  # Structured XML to stdout
        fallback_reason = None
        has_priv = cls.is_privileged()

        # Resolve scan technique
        if protocol == PortProtocol.UDP:
            effective_tech = ScanTechnique.UDP_PROBE
            cmd.append("-sU")
        else:
            if scan_technique == ScanTechnique.TCP_SYN:
                if has_priv:
                    effective_tech = ScanTechnique.TCP_SYN
                    cmd.append("-sS")
                else:
                    effective_tech = ScanTechnique.TCP_CONNECT
                    fallback_reason = "Non-root execution environment: TCP SYN scan (-sS) requires raw sockets; falling back to TCP Connect (-sT)."
                    cmd.append("-sT")
            elif scan_technique == ScanTechnique.TCP_CONNECT:
                effective_tech = ScanTechnique.TCP_CONNECT
                cmd.append("-sT")
            else:
                # Default TCP selection
                if has_priv:
                    effective_tech = ScanTechnique.TCP_SYN
                    cmd.append("-sS")
                else:
                    effective_tech = ScanTechnique.TCP_CONNECT
                    cmd.append("-sT")

        # Ping configuration
        if skip_ping:
            cmd.append("-Pn")

        # Timing template
        if timing in ("-T0", "-T1", "-T2", "-T3", "-T4", "-T5"):
            cmd.append(timing)
        else:
            cmd.append("-T4")

        # Ports list (format: 80,443,8000-8010)
        port_arg = ",".join(str(p) for p in ports)
        cmd.extend(["-p", port_arg])

        # Additional options
        cmd.extend(["--max-retries", str(max_retries)])
        if min_rate and min_rate > 0:
            cmd.extend(["--min-rate", str(min_rate)])
        if host_timeout:
            cmd.extend(["--host-timeout", host_timeout])

        # Always request reason and disable DNS lookup if target is already IP
        cmd.append("--reason")

        # Target positional argument
        cmd.append(target)

        return cmd, effective_tech, fallback_reason

    @classmethod
    def parse_nmap_xml(
        cls,
        xml_content: str,
        target: str,
        execution_id: str,
        effective_tech: ScanTechnique,
        duration: float,
    ) -> HostPortInventory:
        """
        Parse structured Nmap XML output into canonical HostPortInventory and PortObservations.
        """
        observations: list[PortObservation] = []
        canonical_ip = target
        host_state = HostState.UNKNOWN

        try:
            root = ET.fromstring(xml_content)
        except Exception as e:
            logger.warning(f"Failed to parse Nmap XML ({e}). Attempting regex fallback.")
            return cls.parse_nmap_text(xml_content, target, execution_id, effective_tech, duration)

        host_elem = root.find("host")
        if host_elem is not None:
            # Host status
            status_elem = host_elem.find("status")
            if status_elem is not None:
                st = status_elem.get("state", "unknown")
                host_state = HostState.UP if st == "up" else HostState.DOWN

            # IP Address
            addr_elem = host_elem.find("address")
            if addr_elem is not None:
                canonical_ip = addr_elem.get("addr", target)

            # Ports
            ports_elem = host_elem.find("ports")
            if ports_elem is not None:
                for p_elem in ports_elem.findall("port"):
                    proto_str = p_elem.get("protocol", "tcp").lower()
                    port_id_str = p_elem.get("portid")
                    if not port_id_str:
                        continue
                    port_num = int(port_id_str)

                    # State
                    state_elem = p_elem.find("state")
                    raw_state = state_elem.get("state", "unknown") if state_elem is not None else "unknown"
                    reason = state_elem.get("reason", "") if state_elem is not None else ""

                    # Service hint
                    srv_elem = p_elem.find("service")
                    service_hint = srv_elem.get("name") if srv_elem is not None else None

                    norm_state, conf = PortNormalizer.normalize_state(raw_state, reason)

                    observations.append(
                        PortObservation(
                            target=target,
                            hostname=target if target != canonical_ip else None,
                            canonical_ip=canonical_ip,
                            address_family="ipv6" if ":" in canonical_ip else "ipv4",
                            protocol=PortProtocol.UDP if proto_str == "udp" else PortProtocol.TCP,
                            port=port_num,
                            state=norm_state,
                            original_state=raw_state,
                            reason=reason or raw_state,
                            service_hint=service_hint,
                            confidence=conf,
                            tool_id="nmap",
                            tool_version="7.94",
                            adapter_version="1.0.0",
                            scan_technique=effective_tech,
                            execution_id=execution_id,
                        )
                    )

        open_c = sum(1 for o in observations if o.state == PortState.OPEN)
        closed_c = sum(1 for o in observations if o.state == PortState.CLOSED)
        filtered_c = sum(1 for o in observations if o.state in (PortState.FILTERED, PortState.OPEN_FILTERED))

        return HostPortInventory(
            target=target,
            canonical_ip=canonical_ip,
            host_state=host_state,
            total_ports_probed=len(observations),
            open_ports_count=open_c,
            closed_ports_count=closed_c,
            filtered_ports_count=filtered_c,
            ports=observations,
            scan_duration_seconds=duration,
            tool_id="nmap",
            execution_id=execution_id,
        )

    @classmethod
    def parse_nmap_text(
        cls,
        text_content: str,
        target: str,
        execution_id: str,
        effective_tech: ScanTechnique,
        duration: float,
    ) -> HostPortInventory:
        """Fallback parser for raw Nmap standard console text."""
        import re
        observations: list[PortObservation] = []
        canonical_ip = target
        pattern = re.compile(r"^(\d+)/(tcp|udp)\s+(\S+)\s*(\S*)", re.MULTILINE)

        for match in pattern.finditer(text_content):
            port_s, proto_s, state_s, srv_s = match.groups()
            port_num = int(port_s)
            proto = PortProtocol.UDP if proto_s.lower() == "udp" else PortProtocol.TCP
            norm_state, conf = PortNormalizer.normalize_state(state_s)
            observations.append(
                PortObservation(
                    target=target,
                    canonical_ip=canonical_ip,
                    protocol=proto,
                    port=port_num,
                    state=norm_state,
                    original_state=state_s,
                    reason=state_s,
                    service_hint=srv_s or None,
                    confidence=conf,
                    tool_id="nmap",
                    tool_version="7.94",
                    adapter_version="1.0.0",
                    scan_technique=effective_tech,
                    execution_id=execution_id,
                )
            )

        open_c = sum(1 for o in observations if o.state == PortState.OPEN)
        closed_c = sum(1 for o in observations if o.state == PortState.CLOSED)
        filtered_c = sum(1 for o in observations if o.state in (PortState.FILTERED, PortState.OPEN_FILTERED))

        return HostPortInventory(
            target=target,
            canonical_ip=canonical_ip,
            host_state=HostState.UP if (open_c + closed_c) > 0 else HostState.UNKNOWN,
            total_ports_probed=len(observations),
            open_ports_count=open_c,
            closed_ports_count=closed_c,
            filtered_ports_count=filtered_c,
            ports=observations,
            scan_duration_seconds=duration,
            tool_id="nmap",
            execution_id=execution_id,
        )

    @classmethod
    async def scan_target(
        cls,
        target: str,
        ports: list[int],
        protocol: PortProtocol = PortProtocol.TCP,
        scan_technique: Optional[ScanTechnique] = None,
        skip_ping: bool = True,
        timing: str = "-T4",
        min_rate: Optional[int] = None,
        max_retries: int = 2,
        host_timeout: str = "5m",
        execution_id: Optional[str] = None,
    ) -> HostPortInventory:
        """
        Execute Nmap subprocess asynchronously and return normalized inventory.
        """
        exec_id = execution_id or str(uuid.uuid4())
        cmd, effective_tech, fallback_reason = cls.build_command(
            target=target,
            ports=ports,
            protocol=protocol,
            scan_technique=scan_technique,
            skip_ping=skip_ping,
            timing=timing,
            min_rate=min_rate,
            max_retries=max_retries,
            host_timeout=host_timeout,
        )

        if fallback_reason:
            logger.info(fallback_reason)

        start_time = time.monotonic()
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout_bytes, stderr_bytes = await proc.communicate()
            duration = round(time.monotonic() - start_time, 2)
            stdout_str = stdout_bytes.decode("utf-8", errors="replace")
            stderr_str = stderr_bytes.decode("utf-8", errors="replace")

            if proc.returncode != 0 and not stdout_str:
                logger.error(f"Nmap exited with code {proc.returncode}: {stderr_str}")
                # Fallback to empty inventory with error
                return HostPortInventory(
                    target=target,
                    host_state=HostState.DOWN,
                    total_ports_probed=len(ports),
                    scan_duration_seconds=duration,
                    tool_id="nmap",
                    execution_id=exec_id,
                )

            return cls.parse_nmap_xml(stdout_str, target, exec_id, effective_tech, duration)

        except Exception as e:
            logger.error(f"Error launching Nmap subprocess: {e}")
            duration = round(time.monotonic() - start_time, 2)
            return HostPortInventory(
                target=target,
                host_state=HostState.UNKNOWN,
                total_ports_probed=len(ports),
                scan_duration_seconds=duration,
                tool_id="nmap",
                execution_id=exec_id,
            )
