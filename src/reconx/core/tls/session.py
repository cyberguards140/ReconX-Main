"""
ReconX Stage 21 — TLS Session Resumption & Connection Behavior Analysis.
Evaluates TLS session caching, session IDs, and session tickets using two controlled,
non-disruptive sequential connections without initiating state exhaustion or stress testing.
"""

from __future__ import annotations

import asyncio
import logging
import socket
import ssl
from typing import Optional

from reconx.core.tls.models import SessionResumptionBehavior

logger = logging.getLogger("reconx.core.tls.session")


class SessionResumptionTester:
    """Non-disruptive session resumption tester."""

    def __init__(self, timeout: float = 3.0) -> None:
        self.timeout = timeout

    async def test_resumption(
        self,
        ip: str,
        port: int = 443,
        sni_hostname: Optional[str] = None,
    ) -> SessionResumptionBehavior:
        """
        Execute two sequential connections to verify session reuse capability.
        """
        loop = asyncio.get_running_loop()

        def _sync_test() -> SessionResumptionBehavior:
            res = SessionResumptionBehavior()
            server_name = sni_hostname if sni_hostname else ip

            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

            saved_session = None
            try:
                # 1. First connection to seed session
                with socket.create_connection((ip, port), timeout=self.timeout) as sock1:
                    with ctx.wrap_socket(sock1, server_hostname=server_name) as ssock1:
                        if hasattr(ssock1, "session") and ssock1.session:
                            saved_session = ssock1.session
                            res.method = "session_ticket" if ssock1.session.has_ticket else "session_id"
                        else:
                            res.method = "tls13_ticket_or_unsupported"

                if not saved_session:
                    res.is_supported = False
                    res.details = "No session object returned by server"
                    return res

                # 2. Second connection reusing session
                with socket.create_connection((ip, port), timeout=self.timeout) as sock2:
                    with ctx.wrap_socket(sock2, server_hostname=server_name, session=saved_session) as ssock2:
                        is_reused = getattr(ssock2, "session_reused", False)
                        res.resumption_successful = bool(is_reused)
                        res.is_supported = bool(is_reused)
                        res.details = "Session resumption confirmed" if is_reused else "Server issued new session instead of resuming"

            except Exception as exc:
                res.details = f"Session resumption test could not complete: {exc}"
                logger.debug("Resumption test failed for %s:%d: %s", ip, port, exc)

            return res

        return await loop.run_in_executor(None, _sync_test)


session_tester = SessionResumptionTester()
