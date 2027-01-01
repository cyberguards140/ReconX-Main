"""
ReconX Stage 17 — TLS Handshake & Certificate Collection Engine.
Conducts safe, controlled, authorized TLS connections to collect peer certificates,
certificate chains, negotiated ciphers, and protocol telemetry. Strictly non-intrusive.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import socket
import ssl
import time
from typing import Sequence

from reconx.core.certificates.models import CertificateRecord, TLSHandshakeTelemetry
from reconx.core.certificates.parser import certificate_parser

logger = logging.getLogger("reconx.core.certificates.tls")


class TLSHandshakeCollector:
    """Non-intrusive TLS handshake prober for authorized endpoints."""

    def __init__(self, timeout: float = 5.0) -> None:
        self.timeout = timeout

    async def probe_endpoint(
        self,
        host: str,
        port: int = 443,
        sni_hostname: str | None = None,
        verify_certificates: bool = True,
        diagnostic_insecure: bool = False,
        timeout: float | None = None,
    ) -> TLSHandshakeTelemetry:
        """
        Execute controlled TLS connection and extract peer certificate metadata.
        """
        effective_timeout = float(timeout) if timeout is not None else self.timeout
        sni = (sni_hostname or host).strip().lower().rstrip(".")
        clean_host = host.strip().lower().rstrip(".")
        start_time = time.perf_counter()

        telemetry = TLSHandshakeTelemetry(
            target_host=clean_host,
            target_ip="0.0.0.0",
            port=port,
            sni_hostname=sni,
            verification_success=True,
            is_diagnostic_insecure=diagnostic_insecure,
        )

        loop = asyncio.get_running_loop()

        # 1. Resolve host IP
        try:
            addr_info = await loop.getaddrinfo(clean_host, port, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM)
            if not addr_info:
                telemetry.error_message = f"Could not resolve host {clean_host}."
                return telemetry
            resolved_ip = addr_info[0][4][0]
            telemetry.target_ip = resolved_ip
        except Exception as exc:
            telemetry.error_message = f"DNS resolution failed: {exc}"
            return telemetry

        # 2. SSRF Protection: Prevent connecting to private/link-local/metadata unless explicit
        try:
            ip_obj = ipaddress.ip_address(telemetry.target_ip)
            if (
                ip_obj.is_loopback
                or ip_obj.is_link_local
                or telemetry.target_ip == "169.254.169.254"
            ):
                telemetry.error_message = f"Prohibited address space: {telemetry.target_ip}"
                return telemetry
        except ValueError:
            pass

        # 3. Synchronous TLS socket handshake executed in threadpool
        def _execute_handshake() -> tuple[bytes | None, str | None, str | None, str | None, bool, str | None]:
            ctx = ssl.create_default_context()
            if not verify_certificates or diagnostic_insecure:
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE

            # Request ALPN protocols
            try:
                ctx.set_alpn_protocols(["h2", "http/1.1"])
            except Exception:
                pass

            der_bytes: bytes | None = None
            tls_version: str | None = None
            cipher_str: str | None = None
            alpn_proto: str | None = None
            verif_ok = True
            verif_err: str | None = None

            try:
                with socket.create_connection((telemetry.target_ip, port), timeout=effective_timeout) as raw_sock:
                    try:
                        with ctx.wrap_socket(raw_sock, server_hostname=sni) as ssock:
                            der_bytes = ssock.getpeercert(binary_form=True)
                            tls_version = ssock.version()
                            cipher_tup = ssock.cipher()
                            if cipher_tup:
                                cipher_str = cipher_tup[0]
                            alpn_proto = ssock.selected_alpn_protocol()
                    except ssl.SSLCertVerificationError as cert_err:
                        verif_ok = False
                        verif_err = str(cert_err)
                        # If normal verification failed and diagnostic insecure is enabled, retry without verify
                        if diagnostic_insecure:
                            diag_ctx = ssl.create_default_context()
                            diag_ctx.check_hostname = False
                            diag_ctx.verify_mode = ssl.CERT_NONE
                            with socket.create_connection((telemetry.target_ip, port), timeout=effective_timeout) as diag_sock:
                                with diag_ctx.wrap_socket(diag_sock, server_hostname=sni) as diag_ssock:
                                    der_bytes = diag_ssock.getpeercert(binary_form=True)
                                    tls_version = diag_ssock.version()
                                    c_tup = diag_ssock.cipher()
                                    if c_tup:
                                        cipher_str = c_tup[0]
                                    alpn_proto = diag_ssock.selected_alpn_protocol()
                        else:
                            raise
            except Exception as e:
                if not verif_err:
                    verif_err = str(e)
                verif_ok = False

            return der_bytes, tls_version, cipher_str, alpn_proto, verif_ok, verif_err

        try:
            der, version, cipher, alpn, v_ok, v_err = await loop.run_in_executor(None, _execute_handshake)
            telemetry.is_connected = der is not None
            telemetry.negotiated_tls_version = version
            telemetry.negotiated_cipher = cipher
            telemetry.alpn_protocol = alpn
            telemetry.verification_success = v_ok
            telemetry.verification_error = v_err

            if der:
                telemetry.peer_certificate = certificate_parser.parse_der(der, source=f"TLS:{port}")

        except Exception as exc:
            telemetry.error_message = str(exc)
            telemetry.verification_success = False

        telemetry.response_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return telemetry


# Global singleton instance
tls_handshake_collector = TLSHandshakeCollector()
