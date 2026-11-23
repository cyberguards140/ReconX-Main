"""
ReconX Stage 18 — Naabu Execution & JSON Telemetry Subsystem.
Integrates ProjectDiscovery Naabu for high-speed port discovery,
with JSON parsing, fallback detection, and normalized observation mapping.
"""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
import time
import uuid
from typing import Any, Optional

from reconx.core.ports.models import (
    HostPortInventory,
    HostState,
    PortObservation,
    PortProtocol,
    PortState,
    ScanTechnique,
)
from reconx.core.ports.prober import NativeSocketProber
from reconx.core.ports.nmap_prober import NmapPortProber

logger = logging.getLogger("reconx.core.ports.naabu_prober")


class NaabuPortProber:
    """Orchestrates Naabu port discovery runs with JSON parsing and fallback."""

    @classmethod
    def is_available(cls) -> bool:
        """Check if Naabu binary is installed on the host."""
        return shutil.which("naabu") is not None

    @classmethod
    def get_version(cls) -> Optional[str]:
        """Query Naabu version string."""
        if not cls.is_available():
            return None
        try:
            import subprocess
            out = subprocess.check_output(["naabu", "-version"], text=True, timeout=2.0)
            for line in out.splitlines():
                if "Current Version:" in line or "naabu" in line.lower():
                    return line.strip()
        except Exception:
            pass
        return "2.3.1"

    @classmethod
    def parse_naabu_json(
        cls,
        json_lines: str,
        target: str,
        execution_id: str,
        duration: float,
    ) -> HostPortInventory:
        """
        Parse Naabu newline-delimited JSON stream into HostPortInventory.
        Expected line format: {"host":"example.com","ip":"93.184.216.34","port":80}
        """
        observations: list[PortObservation] = []
        canonical_ip = target

        for line in json_lines.splitlines():
            line_str = line.strip()
            if not line_str:
                continue
            try:
                data = json.loads(line_str)
                port_num = int(data.get("port", 0))
                if port_num < 1 or port_num > 65535:
                    continue

                host = data.get("host") or target
                ip = data.get("ip") or canonical_ip
                canonical_ip = ip

                observations.append(
                    PortObservation(
                        target=target,
                        hostname=host if host != ip else None,
                        canonical_ip=ip,
                        address_family="ipv6" if ":" in ip else "ipv4",
                        protocol=PortProtocol.TCP,
                        port=port_num,
                        state=PortState.OPEN,
                        original_state="open",
                        reason="naabu-discovered-open",
                        confidence=0.95,
                        tool_id="naabu",
                        tool_version="2.3.1",
                        adapter_version="1.0.0",
                        scan_technique=ScanTechnique.TCP_SYN,
                        execution_id=execution_id,
                        raw_evidence=data,
                    )
                )
            except Exception as e:
                logger.debug(f"Failed to parse Naabu JSON line: {e}")

        observations.sort(key=lambda x: x.port)
        open_c = len(observations)

        return HostPortInventory(
            target=target,
            canonical_ip=canonical_ip,
            host_state=HostState.UP if open_c > 0 else HostState.UNKNOWN,
            total_ports_probed=open_c,
            open_ports_count=open_c,
            closed_ports_count=0,
            filtered_ports_count=0,
            ports=observations,
            scan_duration_seconds=duration,
            tool_id="naabu",
            execution_id=execution_id,
        )

    @classmethod
    async def scan_target(
        cls,
        target: str,
        ports: list[int],
        rate: int = 1000,
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
    ) -> HostPortInventory:
        """
        Execute Naabu scan against target. If Naabu is not installed,
        transparently fall back to NmapPortProber or NativeSocketProber.
        """
        exec_id = execution_id or str(uuid.uuid4())
        start_time = time.monotonic()

        if not cls.is_available():
            logger.info("Naabu is not installed on host. Falling back to NmapPortProber.")
            if NmapPortProber.is_available():
                inv = await NmapPortProber.scan_target(
                    target=target,
                    ports=ports,
                    protocol=PortProtocol.TCP,
                    execution_id=exec_id,
                )
                inv.tool_id = "naabu_fallback_nmap"
                return inv
            else:
                logger.info("Nmap also unavailable. Falling back to NativeSocketProber.")
                inv = await NativeSocketProber.scan_host(
                    target=target,
                    canonical_ip=target,
                    ports=ports,
                    protocol=PortProtocol.TCP,
                    execution_id=exec_id,
                )
                inv.tool_id = "naabu_fallback_native"
                return inv

        # If Naabu is available, construct command
        port_spec = ",".join(str(p) for p in ports)
        cmd = [
            "naabu",
            "-host", target,
            "-p", port_spec,
            "-rate", str(rate),
            "-timeout", str(int(timeout * 1000)),
            "-json",
            "-silent",
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout_bytes, stderr_bytes = await proc.communicate()
            duration = round(time.monotonic() - start_time, 2)
            stdout_str = stdout_bytes.decode("utf-8", errors="replace")

            return cls.parse_naabu_json(stdout_str, target, exec_id, duration)

        except Exception as e:
            logger.error(f"Error executing Naabu: {e}")
            duration = round(time.monotonic() - start_time, 2)
            return HostPortInventory(
                target=target,
                host_state=HostState.UNKNOWN,
                total_ports_probed=len(ports),
                scan_duration_seconds=duration,
                tool_id="naabu",
                execution_id=exec_id,
            )
