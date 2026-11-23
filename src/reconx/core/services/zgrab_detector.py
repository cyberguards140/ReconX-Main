"""
ReconX Stage 19 — ZGrab2 Service Detector Adapter.
Provides integration with ZGrab2 for application-layer handshakes where available,
with graceful degradation to native Python probers when uninstalled.
"""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
import time
import uuid
from typing import Any, Optional

from reconx.core.services.models import (
    RecognitionMethod,
    ServiceConfidence,
    ServiceObservation,
    ServiceState,
)

logger = logging.getLogger("reconx.core.services.zgrab_detector")


class ZGrabServiceDetector:
    """ZGrab2 application-layer service scanner adapter."""

    @classmethod
    def is_available(cls) -> bool:
        """Check if zgrab2 binary is present on system PATH."""
        return shutil.which("zgrab2") is not None

    @classmethod
    def get_version(cls) -> Optional[str]:
        """Retrieve ZGrab2 version if installed."""
        if not cls.is_available():
            return None
        try:
            import subprocess
            out = subprocess.check_output(["zgrab2", "version"], text=True, timeout=2.0)
            return out.strip()
        except Exception:
            return "zgrab2"

    @classmethod
    async def detect_services(
        cls,
        target: str,
        canonical_ip: str,
        ports: list[int],
        transport: str = "tcp",
        protocol: str = "http",
        timeout: float = 10.0,
        execution_id: Optional[str] = None,
    ) -> list[ServiceObservation]:
        """
        Execute ZGrab2 module scan against target IP and ports.
        Gracefully returns empty list if zgrab2 is not installed.
        """
        if not cls.is_available():
            logger.debug("zgrab2 is not installed on system; native probers will be used.")
            return []

        # If zgrab2 is available, pipe target IP into zgrab2 <module>
        exec_id = execution_id or f"zgrab-{uuid.uuid4().hex[:8]}"
        observations: list[ServiceObservation] = []
        zgrab_module = protocol.lower()

        for port in ports:
            cmd = ["zgrab2", zgrab_module, "-p", str(port), "-t", f"{int(timeout)}s"]
            input_data = f"{canonical_ip}\n".encode("utf-8")
            start = time.perf_counter()
            try:
                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, _ = await asyncio.wait_for(proc.communicate(input=input_data), timeout=timeout + 2.0)
                elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
                raw_json = stdout.decode("utf-8", errors="replace").strip()
                if not raw_json:
                    continue

                for line in raw_json.splitlines():
                    if not line.strip():
                        continue
                    try:
                        record = json.loads(line)
                        data = record.get("data", {}).get(zgrab_module, {})
                        status = data.get("status", "")
                        if status == "success":
                            result = data.get("result", {})
                            observations.append(
                                ServiceObservation(
                                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                                    target=target,
                                    canonical_ip=canonical_ip,
                                    port=port,
                                    transport=transport,
                                    protocol=protocol,
                                    service_name=f"ZGrab {protocol.upper()}",
                                    state=ServiceState.IDENTIFIED,
                                    confidence=ServiceConfidence.CONFIRMED,
                                    confidence_score=1.0,
                                    detection_method=RecognitionMethod.NATIVE_PROBE,
                                    rtt_ms=elapsed_ms,
                                    tool_id="zgrab2",
                                    execution_id=exec_id,
                                    raw_evidence=result,
                                )
                            )
                    except json.JSONDecodeError:
                        continue
            except Exception as e:
                logger.debug(f"ZGrab2 execution error on {canonical_ip}:{port}: {e}")

        return observations
