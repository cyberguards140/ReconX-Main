"""
ReconX Stage 21 — OpenSSL CLI TLS Adapter.
Wraps /usr/bin/openssl s_client to inspect TLS endpoints, certificates,
cipher negotiation, and protocol behavior using safe process argument arrays.
"""

from __future__ import annotations

import asyncio
import logging
import re
import shutil
from typing import Optional, Tuple

from reconx.core.certificates.parser import certificate_parser
from reconx.core.tls.ciphers import cipher_registry
from reconx.core.tls.models import TLSObservation

logger = logging.getLogger("reconx.core.tls.adapters.openssl")


class OpenSSLAdapter:
    """Safe process wrapper for OpenSSL s_client."""

    def __init__(self, openssl_bin: Optional[str] = None) -> None:
        self.openssl_bin = openssl_bin or shutil.which("openssl") or "/usr/bin/openssl"

    def is_available(self) -> bool:
        """Check if openssl binary exists."""
        return shutil.which(self.openssl_bin) is not None

    async def probe(
        self,
        ip: str,
        port: int,
        sni_hostname: Optional[str] = None,
        timeout: float = 5.0,
    ) -> Tuple[Optional[str], Optional[str], list[str]]:
        """
        Execute openssl s_client -connect ip:port.
        Returns: (Negotiated Protocol, Negotiated Cipher, List of PEM certificates)
        """
        if not self.is_available():
            logger.warning("OpenSSL binary not available on host")
            return None, None, []

        server_name = sni_hostname if sni_hostname else ip
        cmd = [
            self.openssl_bin,
            "s_client",
            "-connect",
            f"{ip}:{port}",
            "-servername",
            server_name,
            "-showcerts",
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout_data, stderr_data = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            out_str = stdout_data.decode("utf-8", errors="replace")

            # Parse protocol
            proto_match = re.search(r"Protocol\s*:\s*([A-Za-z0-9\._]+)", out_str)
            protocol = proto_match.group(1).strip() if proto_match else None

            # Parse cipher
            cipher_match = re.search(r"Cipher\s*:\s*([A-Za-z0-9_\-]+)", out_str)
            cipher = cipher_match.group(1).strip() if cipher_match else None
            if cipher == "(NONE)" or cipher == "0000":
                cipher = None

            # Parse PEM certs
            pem_certs = re.findall(
                r"(-----BEGIN CERTIFICATE-----[\s\S]+?-----END CERTIFICATE-----)",
                out_str,
            )

            return protocol, cipher, pem_certs

        except Exception as exc:
            logger.debug("OpenSSL s_client probe failed: %s", exc)
            return None, None, []


openssl_adapter = OpenSSLAdapter()
