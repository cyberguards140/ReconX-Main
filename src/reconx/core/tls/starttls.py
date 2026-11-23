"""
ReconX Stage 21 — STARTTLS Protocol Intelligence & Secure Upgrade Probing.
Coordinates safe, read-only STARTTLS negotiation across SMTP, IMAP, POP3, FTP,
and LDAP services without attempting authentication, credential exchange, or mail relaying.
"""

from __future__ import annotations

import asyncio
import logging
import socket
import ssl
from typing import Optional, Tuple

from reconx.core.certificates.models import CertificateRecord
from reconx.core.certificates.parser import certificate_parser
from reconx.core.tls.models import STARTTLSResult

logger = logging.getLogger("reconx.core.tls.starttls")


class STARTTLSCoordinator:
    """Read-only coordinator for STARTTLS handshake upgrades."""

    def __init__(self, timeout: float = 5.0) -> None:
        self.timeout = timeout

    async def probe_starttls(
        self,
        ip: str,
        port: int,
        protocol: str = "smtp",
        sni_hostname: Optional[str] = None,
    ) -> Tuple[STARTTLSResult, Optional[CertificateRecord], Optional[str], Optional[str]]:
        """
        Conduct protocol-aware STARTTLS handshake.
        Returns: (STARTTLSResult, Peer CertificateRecord, Negotiated TLS Version, Negotiated Cipher)
        """
        loop = asyncio.get_running_loop()
        clean_proto = protocol.lower().strip()

        def _sync_starttls_probe() -> Tuple[STARTTLSResult, Optional[CertificateRecord], Optional[str], Optional[str]]:
            res = STARTTLSResult(protocol=clean_proto)
            peer_cert: Optional[CertificateRecord] = None
            negotiated_ver: Optional[str] = None
            negotiated_ciph: Optional[str] = None

            if clean_proto not in ("smtp", "imap", "pop3", "ftp"):
                res.error_message = f"Unsupported STARTTLS protocol: {clean_proto}"
                return res, None, None, None

            try:
                with socket.create_connection((ip, port), timeout=self.timeout) as raw_sock:
                    raw_sock.settimeout(self.timeout)

                    # 1. Protocol-specific plaintext pre-handshake
                    if clean_proto == "smtp":
                        # Read 220 banner
                        greeting = raw_sock.recv(1024).decode("latin-1", errors="replace")
                        res.banner = greeting.strip()
                        # Send EHLO
                        raw_sock.sendall(b"EHLO reconx.local\r\n")
                        ehlo_resp = raw_sock.recv(2048).decode("latin-1", errors="replace")
                        if "STARTTLS" in ehlo_resp.upper():
                            res.starttls_advertised = True
                            # Issue STARTTLS command
                            raw_sock.sendall(b"STARTTLS\r\n")
                            stls_resp = raw_sock.recv(1024).decode("latin-1", errors="replace")
                            if stls_resp.startswith("220"):
                                res.starttls_accepted = True
                            else:
                                res.error_message = f"SMTP STARTTLS rejected: {stls_resp.strip()}"
                                return res, None, None, None
                        else:
                            res.error_message = "SMTP STARTTLS not advertised in EHLO response"
                            return res, None, None, None

                    elif clean_proto == "imap":
                        # Read greeting * OK
                        greeting = raw_sock.recv(1024).decode("latin-1", errors="replace")
                        res.banner = greeting.strip()
                        raw_sock.sendall(b"a001 STARTTLS\r\n")
                        imap_resp = raw_sock.recv(1024).decode("latin-1", errors="replace")
                        if "OK" in imap_resp.upper():
                            res.starttls_advertised = True
                            res.starttls_accepted = True
                        else:
                            res.error_message = f"IMAP STARTTLS rejected: {imap_resp.strip()}"
                            return res, None, None, None

                    elif clean_proto == "pop3":
                        # Read greeting +OK
                        greeting = raw_sock.recv(1024).decode("latin-1", errors="replace")
                        res.banner = greeting.strip()
                        raw_sock.sendall(b"STLS\r\n")
                        pop_resp = raw_sock.recv(1024).decode("latin-1", errors="replace")
                        if pop_resp.startswith("+OK"):
                            res.starttls_advertised = True
                            res.starttls_accepted = True
                        else:
                            res.error_message = f"POP3 STLS rejected: {pop_resp.strip()}"
                            return res, None, None, None

                    elif clean_proto == "ftp":
                        # Read greeting 220
                        greeting = raw_sock.recv(1024).decode("latin-1", errors="replace")
                        res.banner = greeting.strip()
                        raw_sock.sendall(b"AUTH TLS\r\n")
                        ftp_resp = raw_sock.recv(1024).decode("latin-1", errors="replace")
                        if ftp_resp.startswith("234"):
                            res.starttls_advertised = True
                            res.starttls_accepted = True
                        else:
                            res.error_message = f"FTP AUTH TLS rejected: {ftp_resp.strip()}"
                            return res, None, None, None

                    else:
                        res.error_message = f"Unsupported STARTTLS protocol: {clean_proto}"
                        return res, None, None, None

                    # 2. TLS Socket Upgrade
                    ctx = ssl.create_default_context()
                    ctx.check_hostname = False
                    ctx.verify_mode = ssl.CERT_NONE
                    server_name = sni_hostname if sni_hostname else ip

                    with ctx.wrap_socket(raw_sock, server_hostname=server_name) as ssock:
                        res.tls_negotiated = True
                        negotiated_ver = ssock.version()
                        ciph = ssock.cipher()
                        if ciph:
                            negotiated_ciph = ciph[0]
                        der = ssock.getpeercert(binary_form=True)
                        if der:
                            peer_cert = certificate_parser.parse_der(der, source=f"STARTTLS:{clean_proto.upper()}:{port}")

            except Exception as exc:
                res.error_message = str(exc)
                logger.debug("STARTTLS upgrade failed for %s:%d (%s): %s", ip, port, clean_proto, exc)

            return res, peer_cert, negotiated_ver, negotiated_ciph

        return await loop.run_in_executor(None, _sync_starttls_probe)


starttls_coordinator = STARTTLSCoordinator()
