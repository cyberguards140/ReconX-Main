"""
ReconX Stage 21 — Nmap TLS Scripts Adapter.
Executes Nmap with ssl-enum-ciphers and ssl-cert NSE scripts via unprivileged safe modes (-sT).
Parses structured XML for supported cipher suites, grades, and protocol version matrices.
"""

from __future__ import annotations

import asyncio
import logging
import shutil
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional

from reconx.core.tls.ciphers import cipher_registry
from reconx.core.tls.models import TLSCipherSuite, TLSVersionEnum

logger = logging.getLogger("reconx.core.tls.adapters.nmap_tls")


class NmapTLSAdapter:
    """Adapter for Nmap SSL/TLS NSE scripts."""

    def __init__(self, nmap_bin: Optional[str] = None) -> None:
        self.nmap_bin = nmap_bin or shutil.which("nmap") or "/usr/bin/nmap"

    def is_available(self) -> bool:
        """Check if nmap binary is available."""
        return shutil.which(self.nmap_bin) is not None

    def build_command(
        self,
        target: str,
        port: int = 443,
        scripts: Optional[List[str]] = None,
    ) -> List[str]:
        """Construct safe command line arguments."""
        script_list = scripts or ["ssl-enum-ciphers", "ssl-cert"]
        return [
            self.nmap_bin,
            "-p",
            str(port),
            "--script",
            ",".join(script_list),
            "-sT",
            "-Pn",
            "-oX",
            "-",
            target,
        ]

    def parse_nmap_tls_xml(self, xml_content: str) -> Dict[str, List[TLSCipherSuite]]:
        """
        Extract supported protocols and cipher suites from Nmap XML.
        Returns: { 'TLSv1.2': [TLSCipherSuite, ...], 'TLSv1.3': [...] }
        """
        results: Dict[str, List[TLSCipherSuite]] = {}
        if not xml_content or not xml_content.strip():
            return results

        try:
            root = ET.fromstring(xml_content)
            for script_elem in root.findall(".//script[@id='ssl-enum-ciphers']"):
                for proto_table in script_elem.findall("./table"):
                    proto_key = proto_table.get("key")
                    if not proto_key or not proto_key.startswith(("TLS", "SSL")):
                        continue

                    ciphers_list: List[TLSCipherSuite] = []
                    ciphers_table = proto_table.find("./table[@key='ciphers']")
                    if ciphers_table is not None:
                        for cipher_row in ciphers_table.findall("./table"):
                            c_name = cipher_row.findtext("./elem[@key='name']")
                            if c_name:
                                suite = cipher_registry.get_by_name(c_name)
                                if suite:
                                    ciphers_list.append(suite)

                    if ciphers_list:
                        results[proto_key] = ciphers_list

        except Exception as exc:
            logger.debug("Failed to parse Nmap TLS XML: %s", exc)

        return results

    async def run_scan(
        self,
        target: str,
        port: int = 443,
        timeout: float = 30.0,
    ) -> Dict[str, List[TLSCipherSuite]]:
        """Run Nmap TLS probe and parse results."""
        if not self.is_available():
            logger.warning("Nmap binary not available")
            return {}

        cmd = self.build_command(target, port)
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout_data, stderr_data = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            xml_text = stdout_data.decode("utf-8", errors="replace")
            return self.parse_nmap_tls_xml(xml_text)
        except Exception as exc:
            logger.debug("Nmap TLS scan failed: %s", exc)
            return {}


nmap_tls_adapter = NmapTLSAdapter()
