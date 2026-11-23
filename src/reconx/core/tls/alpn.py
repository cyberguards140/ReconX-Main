"""
ReconX Stage 21 — Application-Layer Protocol Negotiation (ALPN) Intelligence.
Probes server ALPN support with client preference vectors (e.g. h2, http/1.1),
evaluates protocol selection, and catalogs modern web protocol capabilities.
"""

from __future__ import annotations

import asyncio
import logging
import socket
import ssl
from typing import List, Optional

from reconx.core.tls.models import ALPNResult

logger = logging.getLogger("reconx.core.tls.alpn")


class ALPNCollector:
    """Prober for ALPN negotiation and protocol selection."""

    DEFAULT_OFFERED = ["h2", "http/1.1"]

    def __init__(self, timeout: float = 4.0) -> None:
        self.timeout = timeout

    async def probe_alpn(
        self,
        ip: str,
        port: int = 443,
        sni_hostname: Optional[str] = None,
        offered_protocols: Optional[List[str]] = None,
    ) -> ALPNResult:
        """
        Execute handshake with client ALPN advertisement and observe server selection.
        """
        loop = asyncio.get_running_loop()
        client_offers = offered_protocols or self.DEFAULT_OFFERED

        def _sync_alpn_probe() -> ALPNResult:
            result = ALPNResult(client_offered=client_offers)
            if not ssl.HAS_ALPN:
                logger.warning("Local SSL build does not support ALPN")
                return result

            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            try:
                ctx.set_alpn_protocols(client_offers)
            except Exception as e:
                logger.debug("Failed to set ALPN protocols on context: %s", e)
                return result

            server_name = sni_hostname if sni_hostname else ip
            try:
                with socket.create_connection((ip, port), timeout=self.timeout) as raw_sock:
                    with ctx.wrap_socket(raw_sock, server_hostname=server_name) as ssock:
                        negotiated = ssock.selected_alpn_protocol()
                        result.negotiated = negotiated
                        if negotiated:
                            result.server_supported = [negotiated]
            except Exception as exc:
                logger.debug("ALPN probe encountered error: %s", exc)

            return result

        return await loop.run_in_executor(None, _sync_alpn_probe)


alpn_collector = ALPNCollector()
