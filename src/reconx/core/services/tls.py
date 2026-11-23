"""
ReconX Stage 19 — TLS & STARTTLS Prober for Service Identification.
Provides non-intrusive direct TLS negotiation, ALPN detection, peer certificate
fingerprint extraction, and opportunistic STARTTLS protocol upgrades.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import ssl
import time
from typing import Optional, Tuple
from pydantic import BaseModel, Field

logger = logging.getLogger("reconx.core.services.tls")


class ServiceTLSResult(BaseModel):
    """Result of TLS or STARTTLS negotiation during service identification."""
    tls_negotiated: bool = False
    starttls_negotiated: bool = False
    tls_version: Optional[str] = None
    cipher_suite: Optional[str] = None
    alpn_selected: Optional[str] = None
    cert_fingerprint_sha256: Optional[str] = None
    cert_subject: Optional[str] = None
    cert_san: list[str] = Field(default_factory=list)
    rtt_ms: Optional[float] = None
    error: Optional[str] = None


class ServiceTLSProber:
    """Handles direct TLS encapsulation and STARTTLS upgrade handshakes."""

    @classmethod
    def _create_ssl_context(cls, alpn_protocols: Optional[list[str]] = None) -> ssl.SSLContext:
        """Create a permissive, non-blocking SSL context for reconnaissance."""
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        if alpn_protocols:
            try:
                ctx.set_alpn_protocols(alpn_protocols)
            except (NotImplementedError, AttributeError):
                pass
        return ctx

    @classmethod
    async def probe_direct_tls(
        cls,
        host: str,
        port: int,
        timeout: float = 3.0,
        alpn_protocols: Optional[list[str]] = None,
        sni: Optional[str] = None,
    ) -> ServiceTLSResult:
        """
        Attempt a direct TLS handshake with the given host:port.
        Extracts negotiated version, cipher, ALPN, and SHA-256 certificate fingerprint.
        """
        start = time.perf_counter()
        server_hostname = sni or host
        ssl_ctx = cls._create_ssl_context(alpn_protocols=alpn_protocols)

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(
                    host,
                    port,
                    ssl=ssl_ctx,
                    server_hostname=server_hostname,
                ),
                timeout=timeout,
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            ssl_obj = writer.get_extra_info("ssl_object")
            tls_version = ssl_obj.version() if ssl_obj else None
            cipher_info = ssl_obj.cipher() if ssl_obj else None
            cipher_name = cipher_info[0] if cipher_info else None
            alpn = ssl_obj.selected_alpn_protocol() if ssl_obj else None

            # Certificate fingerprint
            cert_fp = None
            cert_subject = None
            cert_san: list[str] = []
            if ssl_obj:
                try:
                    der = ssl_obj.getpeercert(binary_form=True)
                    if der:
                        cert_fp = hashlib.sha256(der).hexdigest()
                    parsed = ssl_obj.getpeercert()
                    if parsed:
                        if "subject" in parsed:
                            subj_parts = [
                                f"{t[0][0]}={t[0][1]}" for t in parsed["subject"] if t and t[0]
                            ]
                            cert_subject = ", ".join(subj_parts)
                        if "subjectAltName" in parsed:
                            cert_san = [val for _, val in parsed["subjectAltName"]]
                except Exception as e:
                    logger.debug(f"Certificate extraction notice for {host}:{port}: {e}")

            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

            return ServiceTLSResult(
                tls_negotiated=True,
                starttls_negotiated=False,
                tls_version=tls_version,
                cipher_suite=cipher_name,
                alpn_selected=alpn,
                cert_fingerprint_sha256=cert_fp,
                cert_subject=cert_subject,
                cert_san=cert_san,
                rtt_ms=elapsed_ms,
            )
        except asyncio.TimeoutError:
            return ServiceTLSResult(
                tls_negotiated=False,
                error="TLS handshake timed out",
                rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
            )
        except Exception as exc:
            return ServiceTLSResult(
                tls_negotiated=False,
                error=str(exc),
                rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
            )

    @classmethod
    async def probe_smtp_starttls(
        cls,
        host: str,
        port: int = 25,
        timeout: float = 3.0,
    ) -> ServiceTLSResult:
        """
        Check for SMTP STARTTLS capability and negotiate upgrade.
        """
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port),
                timeout=timeout,
            )
            # 1. Read greeting
            greeting = await asyncio.wait_for(reader.read(512), timeout=timeout)
            if not greeting or not greeting.startswith(b"220"):
                writer.close()
                return ServiceTLSResult(error="Invalid SMTP greeting")

            # 2. Send EHLO
            writer.write(b"EHLO reconx.local\r\n")
            await writer.drain()
            ehlo_resp = await asyncio.wait_for(reader.read(1024), timeout=timeout)

            # 3. Check for STARTTLS
            if b"STARTTLS" not in ehlo_resp.upper():
                writer.close()
                return ServiceTLSResult(
                    tls_negotiated=False,
                    starttls_negotiated=False,
                    error="STARTTLS not advertised in EHLO response",
                    rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
                )

            # 4. Request STARTTLS
            writer.write(b"STARTTLS\r\n")
            await writer.drain()
            stls_resp = await asyncio.wait_for(reader.read(256), timeout=timeout)
            if not stls_resp.startswith(b"220"):
                writer.close()
                return ServiceTLSResult(
                    tls_negotiated=False,
                    starttls_negotiated=False,
                    error=f"STARTTLS rejected: {stls_resp.decode('ascii', errors='replace').strip()}",
                    rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
                )

            # Upgrade stream via loop.start_tls
            loop = asyncio.get_running_loop()
            transport = writer.transport
            protocol = getattr(writer, "_protocol", None)
            ssl_ctx = cls._create_ssl_context()

            # Perform TLS upgrade on socket
            new_transport = await asyncio.wait_for(
                loop.start_tls(
                    transport,
                    protocol,
                    ssl_ctx,
                    server_side=False,
                    server_hostname=host,
                ),
                timeout=timeout,
            )
            ssl_obj = new_transport.get_extra_info("ssl_object")
            tls_version = ssl_obj.version() if ssl_obj else None
            cipher_info = ssl_obj.cipher() if ssl_obj else None
            cipher_name = cipher_info[0] if cipher_info else None
            cert_fp = None
            if ssl_obj:
                der = ssl_obj.getpeercert(binary_form=True)
                if der:
                    cert_fp = hashlib.sha256(der).hexdigest()

            new_transport.close()
            return ServiceTLSResult(
                tls_negotiated=True,
                starttls_negotiated=True,
                tls_version=tls_version,
                cipher_suite=cipher_name,
                cert_fingerprint_sha256=cert_fp,
                rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
            )
        except Exception as exc:
            return ServiceTLSResult(
                tls_negotiated=False,
                starttls_negotiated=False,
                error=str(exc),
                rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
            )

    @classmethod
    async def probe_imap_starttls(
        cls,
        host: str,
        port: int = 143,
        timeout: float = 3.0,
    ) -> ServiceTLSResult:
        """Check for IMAP STARTTLS capability and negotiate upgrade."""
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port),
                timeout=timeout,
            )
            greeting = await asyncio.wait_for(reader.read(512), timeout=timeout)
            if not greeting or not greeting.startswith(b"* OK"):
                writer.close()
                return ServiceTLSResult(error="Invalid IMAP greeting")

            writer.write(b"a001 STARTTLS\r\n")
            await writer.drain()
            resp = await asyncio.wait_for(reader.read(512), timeout=timeout)
            if b"OK" not in resp:
                writer.close()
                return ServiceTLSResult(
                    tls_negotiated=False,
                    starttls_negotiated=False,
                    error=f"IMAP STARTTLS rejected: {resp.decode('ascii', errors='replace').strip()}",
                    rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
                )

            loop = asyncio.get_running_loop()
            new_transport = await asyncio.wait_for(
                loop.start_tls(
                    writer.transport,
                    getattr(writer, "_protocol", None),
                    cls._create_ssl_context(),
                    server_side=False,
                    server_hostname=host,
                ),
                timeout=timeout,
            )
            ssl_obj = new_transport.get_extra_info("ssl_object")
            tls_version = ssl_obj.version() if ssl_obj else None
            cipher_info = ssl_obj.cipher() if ssl_obj else None
            cert_fp = None
            if ssl_obj:
                der = ssl_obj.getpeercert(binary_form=True)
                if der:
                    cert_fp = hashlib.sha256(der).hexdigest()

            new_transport.close()
            return ServiceTLSResult(
                tls_negotiated=True,
                starttls_negotiated=True,
                tls_version=tls_version,
                cipher_suite=cipher_info[0] if cipher_info else None,
                cert_fingerprint_sha256=cert_fp,
                rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
            )
        except Exception as exc:
            return ServiceTLSResult(
                tls_negotiated=False,
                starttls_negotiated=False,
                error=str(exc),
                rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
            )

    @classmethod
    async def probe_pop3_starttls(
        cls,
        host: str,
        port: int = 110,
        timeout: float = 3.0,
    ) -> ServiceTLSResult:
        """Check for POP3 STLS capability and negotiate upgrade."""
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port),
                timeout=timeout,
            )
            greeting = await asyncio.wait_for(reader.read(512), timeout=timeout)
            if not greeting or not greeting.startswith(b"+OK"):
                writer.close()
                return ServiceTLSResult(error="Invalid POP3 greeting")

            writer.write(b"STLS\r\n")
            await writer.drain()
            resp = await asyncio.wait_for(reader.read(256), timeout=timeout)
            if not resp.startswith(b"+OK"):
                writer.close()
                return ServiceTLSResult(
                    tls_negotiated=False,
                    starttls_negotiated=False,
                    error=f"POP3 STLS rejected: {resp.decode('ascii', errors='replace').strip()}",
                    rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
                )

            loop = asyncio.get_running_loop()
            new_transport = await asyncio.wait_for(
                loop.start_tls(
                    writer.transport,
                    getattr(writer, "_protocol", None),
                    cls._create_ssl_context(),
                    server_side=False,
                    server_hostname=host,
                ),
                timeout=timeout,
            )
            ssl_obj = new_transport.get_extra_info("ssl_object")
            tls_version = ssl_obj.version() if ssl_obj else None
            cipher_info = ssl_obj.cipher() if ssl_obj else None
            cert_fp = None
            if ssl_obj:
                der = ssl_obj.getpeercert(binary_form=True)
                if der:
                    cert_fp = hashlib.sha256(der).hexdigest()

            new_transport.close()
            return ServiceTLSResult(
                tls_negotiated=True,
                starttls_negotiated=True,
                tls_version=tls_version,
                cipher_suite=cipher_info[0] if cipher_info else None,
                cert_fingerprint_sha256=cert_fp,
                rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
            )
        except Exception as exc:
            return ServiceTLSResult(
                tls_negotiated=False,
                starttls_negotiated=False,
                error=str(exc),
                rtt_ms=round((time.perf_counter() - start) * 1000.0, 2),
            )
