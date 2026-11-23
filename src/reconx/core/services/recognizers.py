"""
ReconX Stage 19 — Native Protocol Recognizers & Probers Subsystem.
Implements asynchronous, non-destructive, read-only protocol handshakes
for all 32 catalogued network services.
Strictly zero credentials, zero exploitation, zero state-changing commands.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import re
import socket
import struct
import time
import uuid
from typing import Any, Optional

from reconx.core.services.catalogue import ProtocolCatalogueRegistry
from reconx.core.services.models import (
    RecognitionMethod,
    ServiceConfidence,
    ServiceObservation,
    ServiceState,
)
from reconx.core.services.tls import ServiceTLSProber

logger = logging.getLogger("reconx.core.services.recognizers")


class BaseServiceRecognizer:
    """Base interface for protocol-specific service recognizers."""

    protocol_id: str = "unknown"
    service_name: str = "Unknown Service"
    default_ports: list[int] = []

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        """Execute non-destructive probe and return observation if matched."""
        raise NotImplementedError


class HttpServiceRecognizer(BaseServiceRecognizer):
    """HTTP web service recognizer using non-destructive HEAD/GET requests."""

    protocol_id = "http"
    service_name = "HTTP Web Server"
    default_ports = [80, 8080, 8000, 8888]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        req_host = sni or host
        req = (
            f"HEAD / HTTP/1.1\r\n"
            f"Host: {req_host}\r\n"
            f"User-Agent: ReconX-Probe/1.0\r\n"
            f"Accept: */*\r\n"
            f"Connection: close\r\n\r\n"
        ).encode("utf-8")

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(req)
            await writer.drain()

            raw_resp = await asyncio.wait_for(reader.read(4096), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

            if not raw_resp:
                return None

            resp_str = raw_resp.decode("latin-1", errors="replace")
            lines = resp_str.split("\r\n")
            status_line = lines[0] if lines else ""

            if not (status_line.startswith("HTTP/1.") or status_line.startswith("HTTP/2") or status_line.startswith("HTTP/0.9")):
                # Check if server replied with HTML containing HTTP error
                if "<html" in resp_str.lower() or "400 bad request" in resp_str.lower():
                    status_line = "HTTP/1.1 400 Bad Request"
                else:
                    return None

            # Parse headers
            server_hdr: Optional[str] = None
            product: Optional[str] = None
            vendor: Optional[str] = None
            version_hint: Optional[str] = None

            for line in lines[1:]:
                if line.lower().startswith("server:"):
                    server_hdr = line.split(":", 1)[1].strip()
                    break

            if server_hdr:
                prod_part = server_hdr.split()[0] if server_hdr else ""
                if "/" in prod_part:
                    product, version_hint = prod_part.split("/", 1)
                else:
                    product = prod_part

                low_prod = (product or "").lower()
                if "nginx" in low_prod:
                    vendor = "F5 / NGINX"
                elif "apache" in low_prod:
                    vendor = "Apache Software Foundation"
                elif "microsoft-iis" in low_prod or "iis" in low_prod:
                    vendor = "Microsoft Corporation"
                elif "cloudflare" in low_prod:
                    vendor = "Cloudflare"
                elif "caddy" in low_prod:
                    vendor = "Caddy"
                elif "gunicorn" in low_prod:
                    vendor = "Python Software Foundation / Gunicorn"

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                hostname=sni,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="http",
                service_name="HTTP Web Server",
                product=product,
                vendor=vendor,
                version_hint=version_hint,
                banner=status_line[:256] + (f" | Server: {server_hdr}" if server_hdr else ""),
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED,
                confidence_score=1.0,
                detection_method=RecognitionMethod.NATIVE_PROBE,
                tls_observed=False,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
                raw_evidence={"status_line": status_line, "server": server_hdr},
            )
        except Exception as exc:
            logger.debug(f"HTTP probe notice for {host}:{port}: {exc}")
            return None


class HttpsServiceRecognizer(BaseServiceRecognizer):
    """HTTPS web service recognizer using direct TLS handshake and HTTP probe."""

    protocol_id = "https"
    service_name = "HTTPS Web Server"
    default_ports = [443, 8443]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        req_host = sni or host

        # 1. Direct TLS probe
        tls_res = await ServiceTLSProber.probe_direct_tls(
            host=req_host,
            port=port,
            timeout=timeout,
            alpn_protocols=["h2", "http/1.1"],
            sni=req_host,
        )
        if not tls_res.tls_negotiated:
            return None

        # 2. Issue HTTP request over TLS
        server_hdr: Optional[str] = None
        status_line: Optional[str] = None
        product: Optional[str] = None
        vendor: Optional[str] = None
        version_hint: Optional[str] = None

        try:
            ssl_ctx = ServiceTLSProber._create_ssl_context(alpn_protocols=["h2", "http/1.1"])
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(
                    canonical_ip,
                    port,
                    ssl=ssl_ctx,
                    server_hostname=req_host,
                ),
                timeout=timeout,
            )
            req = (
                f"HEAD / HTTP/1.1\r\n"
                f"Host: {req_host}\r\n"
                f"User-Agent: ReconX-Probe/1.0\r\n"
                f"Accept: */*\r\n"
                f"Connection: close\r\n\r\n"
            ).encode("utf-8")
            writer.write(req)
            await writer.drain()

            raw_resp = await asyncio.wait_for(reader.read(4096), timeout=timeout)
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

            if raw_resp:
                resp_str = raw_resp.decode("latin-1", errors="replace")
                lines = resp_str.split("\r\n")
                status_line = lines[0] if lines else ""
                for line in lines[1:]:
                    if line.lower().startswith("server:"):
                        server_hdr = line.split(":", 1)[1].strip()
                        break

            if server_hdr:
                prod_part = server_hdr.split()[0]
                if "/" in prod_part:
                    product, version_hint = prod_part.split("/", 1)
                else:
                    product = prod_part
                low = (product or "").lower()
                if "nginx" in low:
                    vendor = "F5 / NGINX"
                elif "cloudflare" in low:
                    vendor = "Cloudflare"
                elif "apache" in low:
                    vendor = "Apache Software Foundation"
                elif "caddy" in low:
                    vendor = "Caddy"
        except Exception:
            pass

        banner = status_line or f"TLS Handshake ({tls_res.tls_version or 'TLS'})"
        if server_hdr:
            banner += f" | Server: {server_hdr}"

        return ServiceObservation(
            asset_id=f"service:{canonical_ip}:{port}/{transport}",
            target=host,
            hostname=sni,
            canonical_ip=canonical_ip,
            port=port,
            transport=transport,
            protocol="https",
            service_name="HTTPS Web Server",
            product=product,
            vendor=vendor,
            version_hint=version_hint,
            banner=banner[:512],
            state=ServiceState.IDENTIFIED,
            confidence=ServiceConfidence.CONFIRMED,
            confidence_score=1.0,
            detection_method=RecognitionMethod.TLS_ALPN if tls_res.alpn_selected else RecognitionMethod.NATIVE_PROBE,
            tls_observed=True,
            tls_version=tls_res.tls_version,
            alpn_selected=tls_res.alpn_selected,
            cert_fingerprint=tls_res.cert_fingerprint_sha256,
            rtt_ms=tls_res.rtt_ms,
            tool_id="native_prober",
            execution_id=exec_id,
            raw_evidence={
                "tls_version": tls_res.tls_version,
                "cipher_suite": tls_res.cipher_suite,
                "alpn": tls_res.alpn_selected,
                "server": server_hdr,
            },
        )


class SshServiceRecognizer(BaseServiceRecognizer):
    """SSH service recognizer parsing standard identification string."""

    protocol_id = "ssh"
    service_name = "SSH Server"
    default_ports = [22, 2222]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            # Read server identification line
            raw_line = await asyncio.wait_for(reader.readline(), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

            if not raw_line or not (raw_line.startswith(b"SSH-2.0-") or raw_line.startswith(b"SSH-1.")):
                return None

            banner_str = raw_line.decode("utf-8", errors="replace").strip()
            # Parse OpenSSH or Dropbear version
            product: Optional[str] = None
            vendor: Optional[str] = None
            version_hint: Optional[str] = None

            # e.g. SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.10
            parts = banner_str.split("-", 2)
            if len(parts) >= 3:
                software_part = parts[2]
                soft_tokens = software_part.split()
                if soft_tokens:
                    first = soft_tokens[0]
                    if "_" in first:
                        product, version_hint = first.split("_", 1)
                    else:
                        product = first
                if "OpenSSH" in banner_str:
                    vendor = "OpenBSD Project"
                elif "dropbear" in banner_str.lower():
                    vendor = "Matt Johnston (Dropbear)"

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                hostname=sni,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="ssh",
                service_name="SSH Server",
                product=product or "SSH Server",
                vendor=vendor,
                version_hint=version_hint,
                banner=banner_str[:512],
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED,
                confidence_score=1.0,
                detection_method=RecognitionMethod.BANNER_PARSED,
                tls_observed=False,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
                raw_evidence={"raw_banner": banner_str},
            )
        except Exception as exc:
            logger.debug(f"SSH probe notice for {host}:{port}: {exc}")
            return None


class TelnetServiceRecognizer(BaseServiceRecognizer):
    """Telnet service recognizer checking for IAC negotiation bytes or greeting."""

    protocol_id = "telnet"
    service_name = "Telnet Server"
    default_ports = [23]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            raw = await asyncio.wait_for(reader.read(512), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not raw:
                return None

            # Telnet IAC is 0xFF
            is_telnet = b"\xff\xfd" in raw or b"\xff\xfb" in raw or b"\xff\xfe" in raw
            banner_text = raw.decode("latin-1", errors="replace").strip()

            if not is_telnet and not ("login:" in banner_text.lower() or "password:" in banner_text.lower()):
                return None

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="telnet",
                service_name="Telnet Server",
                product="Telnet",
                vendor="Standard RFC 854",
                banner=banner_text[:512],
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED if is_telnet else ServiceConfidence.HIGH,
                confidence_score=1.0 if is_telnet else 0.85,
                detection_method=RecognitionMethod.NATIVE_PROBE,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
            )
        except Exception:
            return None


class RdpServiceRecognizer(BaseServiceRecognizer):
    """RDP recognizer using TPKT + X.224 Connection Request."""

    protocol_id = "rdp"
    service_name = "Remote Desktop Protocol (RDP)"
    default_ports = [3389]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        # Standard X.224 Connection Request TPKT payload
        rdp_cr = (
            b"\x03\x00\x00\x13"  # TPKT Header (length 19)
            b"\x0e\xe0\x00\x00\x00\x00\x00"  # X.224 CR
            b"\x01\x00\x08\x00\x03\x00\x00\x00"  # RDP Negotiation Req
        )
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(rdp_cr)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(256), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp or len(resp) < 4:
                return None

            # TPKT starts with 0x03, byte 5 in Connection Confirm is 0xd0
            if resp[0] == 0x03 and resp[1] == 0x00 and (len(resp) >= 6 and (resp[5] == 0xd0 or resp[5] == 0x02)):
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="rdp",
                    service_name="Remote Desktop Protocol (RDP)",
                    product="Microsoft Terminal Services",
                    vendor="Microsoft Corporation",
                    banner="TPKT / X.224 RDP Connection Confirm",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class VncServiceRecognizer(BaseServiceRecognizer):
    """VNC service recognizer parsing RFB protocol banner."""

    protocol_id = "vnc"
    service_name = "VNC Server (RFB)"
    default_ports = [5900, 5901]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            raw = await asyncio.wait_for(reader.read(256), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not raw or not raw.startswith(b"RFB "):
                return None

            banner_str = raw.decode("latin-1", errors="replace").strip()
            # e.g. RFB 003.008
            version = banner_str.replace("RFB ", "").strip()

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="vnc",
                service_name="VNC Server (RFB)",
                product="VNC Server",
                vendor="RealVNC / TightVNC / TigerVNC",
                version_hint=version,
                banner=banner_str,
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED,
                confidence_score=1.0,
                detection_method=RecognitionMethod.BANNER_PARSED,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
            )
        except Exception:
            return None


class FtpServiceRecognizer(BaseServiceRecognizer):
    """FTP service recognizer parsing 220 banner and testing features."""

    protocol_id = "ftp"
    service_name = "FTP Server"
    default_ports = [21]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            raw = await asyncio.wait_for(reader.read(512), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            if not raw or not raw.startswith(b"220"):
                writer.close()
                return None

            banner = raw.decode("latin-1", errors="replace").strip()
            # Safe non-auth command: FEAT
            writer.write(b"FEAT\r\n")
            await writer.drain()
            feat_resp = b""
            try:
                feat_resp = await asyncio.wait_for(reader.read(512), timeout=timeout)
            except Exception:
                pass
            writer.close()

            product = None
            vendor = None
            version = None
            low_banner = banner.lower()
            if "vsftpd" in low_banner:
                product = "vsftpd"
                vendor = "Chris Evans"
                match = re.search(r"vsftpd\s+([\d\.]+)", banner, re.I)
                if match:
                    version = match.group(1)
            elif "proftpd" in low_banner:
                product = "ProFTPD"
                vendor = "ProFTPD Project"
                match = re.search(r"proftpd\s+([\d\.]+)", banner, re.I)
                if match:
                    version = match.group(1)
            elif "pure-ftpd" in low_banner:
                product = "Pure-FTPd"
                vendor = "Pure-FTPd Team"
            elif "filezilla" in low_banner:
                product = "FileZilla Server"
                vendor = "Tim Kosse"

            starttls_obs = b"AUTH TLS" in feat_resp.upper()

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="ftp",
                service_name="FTP Server",
                product=product or "FTP Server",
                vendor=vendor,
                version_hint=version,
                banner=banner[:512],
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED,
                confidence_score=1.0,
                detection_method=RecognitionMethod.BANNER_PARSED,
                starttls_observed=starttls_obs,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
                raw_evidence={"feat_response": feat_resp.decode("latin-1", errors="replace")[:256]},
            )
        except Exception:
            return None


class FtpsServiceRecognizer(BaseServiceRecognizer):
    """FTPS service recognizer using direct TLS handshake."""

    protocol_id = "ftps"
    service_name = "FTPS Server"
    default_ports = [990]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        tls_res = await ServiceTLSProber.probe_direct_tls(host=host, port=port, timeout=timeout, sni=sni)
        if not tls_res.tls_negotiated:
            return None

        return ServiceObservation(
            asset_id=f"service:{canonical_ip}:{port}/{transport}",
            target=host,
            canonical_ip=canonical_ip,
            port=port,
            transport=transport,
            protocol="ftps",
            service_name="FTPS Server",
            product="FTPS Server",
            banner=f"TLS Encrypted FTP ({tls_res.tls_version or 'TLS'})",
            state=ServiceState.IDENTIFIED,
            confidence=ServiceConfidence.HIGH,
            confidence_score=0.85,
            detection_method=RecognitionMethod.NATIVE_PROBE,
            tls_observed=True,
            tls_version=tls_res.tls_version,
            cert_fingerprint=tls_res.cert_fingerprint_sha256,
            rtt_ms=tls_res.rtt_ms,
            tool_id="native_prober",
            execution_id=exec_id,
        )


class SmtpServiceRecognizer(BaseServiceRecognizer):
    """SMTP service recognizer parsing 220 banner and EHLO capabilities."""

    protocol_id = "smtp"
    service_name = "SMTP Mail Server"
    default_ports = [25, 587]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            greeting = await asyncio.wait_for(reader.read(512), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            if not greeting or not greeting.startswith(b"220"):
                writer.close()
                return None

            banner = greeting.decode("latin-1", errors="replace").strip()

            # Send EHLO
            writer.write(b"EHLO reconx.local\r\n")
            await writer.drain()
            ehlo_resp = await asyncio.wait_for(reader.read(1024), timeout=timeout)
            writer.close()

            product = None
            vendor = None
            version = None
            low = banner.lower()
            if "postfix" in low:
                product = "Postfix"
                vendor = "Wietse Venema"
            elif "exim" in low:
                product = "Exim"
                vendor = "University of Cambridge"
                match = re.search(r"exim\s+([\d\.]+)", banner, re.I)
                if match:
                    version = match.group(1)
            elif "sendmail" in low:
                product = "Sendmail"
                vendor = "Proofpoint / Sendmail Consortium"
            elif "microsoft" in low or "exchange" in low:
                product = "Microsoft Exchange SMTP"
                vendor = "Microsoft Corporation"
            elif "google" in low or "gmail" in low:
                product = "Google Mail ESMTP"
                vendor = "Google LLC"

            starttls_obs = b"STARTTLS" in ehlo_resp.upper()
            proto = "submission" if port == 587 else "smtp"

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol=proto,
                service_name="SMTP Mail Server" if proto == "smtp" else "Mail Submission Server",
                product=product or "SMTP Server",
                vendor=vendor,
                version_hint=version,
                banner=banner[:512],
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED,
                confidence_score=1.0,
                detection_method=RecognitionMethod.BANNER_PARSED,
                starttls_observed=starttls_obs,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
                raw_evidence={"ehlo_capabilities": ehlo_resp.decode("latin-1", errors="replace")[:512]},
            )
        except Exception:
            return None


class SmtpsServiceRecognizer(BaseServiceRecognizer):
    """SMTPS service recognizer using direct TLS handshake."""

    protocol_id = "smtps"
    service_name = "SMTPS Secure Mail Server"
    default_ports = [465]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        tls_res = await ServiceTLSProber.probe_direct_tls(host=host, port=port, timeout=timeout, sni=sni)
        if not tls_res.tls_negotiated:
            return None

        return ServiceObservation(
            asset_id=f"service:{canonical_ip}:{port}/{transport}",
            target=host,
            canonical_ip=canonical_ip,
            port=port,
            transport=transport,
            protocol="smtps",
            service_name="SMTPS Secure Mail Server",
            product="SMTPS Server",
            banner=f"TLS Encrypted SMTP ({tls_res.tls_version or 'TLS'})",
            state=ServiceState.IDENTIFIED,
            confidence=ServiceConfidence.HIGH,
            confidence_score=0.85,
            detection_method=RecognitionMethod.NATIVE_PROBE,
            tls_observed=True,
            tls_version=tls_res.tls_version,
            cert_fingerprint=tls_res.cert_fingerprint_sha256,
            rtt_ms=tls_res.rtt_ms,
            tool_id="native_prober",
            execution_id=exec_id,
        )


class ImapServiceRecognizer(BaseServiceRecognizer):
    """IMAP service recognizer parsing * OK greeting."""

    protocol_id = "imap"
    service_name = "IMAP Mail Server"
    default_ports = [143]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            raw = await asyncio.wait_for(reader.read(512), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            if not raw or not raw.startswith(b"* OK"):
                writer.close()
                return None

            banner = raw.decode("latin-1", errors="replace").strip()
            writer.write(b"a001 CAPABILITY\r\n")
            await writer.drain()
            capa = b""
            try:
                capa = await asyncio.wait_for(reader.read(512), timeout=timeout)
            except Exception:
                pass
            writer.close()

            product = None
            vendor = None
            if "dovecot" in banner.lower():
                product = "Dovecot IMAP"
                vendor = "Dovecot Oy"
            elif "cyrus" in banner.lower():
                product = "Cyrus IMAP"
                vendor = "Carnegie Mellon University"

            starttls_obs = b"STARTTLS" in capa.upper() or b"STARTTLS" in raw.upper()

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="imap",
                service_name="IMAP Mail Server",
                product=product or "IMAP Server",
                vendor=vendor,
                banner=banner[:512],
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED,
                confidence_score=1.0,
                detection_method=RecognitionMethod.BANNER_PARSED,
                starttls_observed=starttls_obs,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
            )
        except Exception:
            return None


class Pop3ServiceRecognizer(BaseServiceRecognizer):
    """POP3 service recognizer parsing +OK greeting."""

    protocol_id = "pop3"
    service_name = "POP3 Mail Server"
    default_ports = [110]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            raw = await asyncio.wait_for(reader.read(512), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            if not raw or not raw.startswith(b"+OK"):
                writer.close()
                return None

            banner = raw.decode("latin-1", errors="replace").strip()
            writer.write(b"CAPA\r\n")
            await writer.drain()
            capa = b""
            try:
                capa = await asyncio.wait_for(reader.read(512), timeout=timeout)
            except Exception:
                pass
            writer.close()

            product = "POP3 Server"
            vendor = None
            if "dovecot" in banner.lower():
                product = "Dovecot POP3"
                vendor = "Dovecot Oy"

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="pop3",
                service_name="POP3 Mail Server",
                product=product,
                vendor=vendor,
                banner=banner[:512],
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED,
                confidence_score=1.0,
                detection_method=RecognitionMethod.BANNER_PARSED,
                starttls_observed=b"STLS" in capa.upper(),
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
            )
        except Exception:
            return None


class DnsServiceRecognizer(BaseServiceRecognizer):
    """DNS service recognizer verifying standard DNS query transaction."""

    protocol_id = "dns"
    service_name = "DNS Name Server"
    default_ports = [53]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        # Standard Root query: ID 0x1234, Flags 0x0100 (RD), 1 Question: . IN NS
        dns_query = (
            b"\x12\x34"  # ID
            b"\x01\x00"  # Flags: standard query, recursion desired
            b"\x00\x01\x00\x00\x00\x00\x00\x00"  # QDCOUNT=1, others 0
            b"\x00"      # Root domain
            b"\x00\x02"  # Type: NS
            b"\x00\x01"  # Class: IN
        )

        try:
            if transport == "udp":
                loop = asyncio.get_running_loop()
                sock = socket.socket(socket.AF_INET if ":" not in canonical_ip else socket.AF_INET6, socket.SOCK_DGRAM)
                sock.setblocking(False)
                sock.sendto(dns_query, (canonical_ip, port))
                resp, _ = await asyncio.wait_for(loop.sock_recvfrom(sock, 1024), timeout=timeout)
                sock.close()
            else:
                # TCP DNS prepends 2-byte length
                tcp_payload = struct.pack("!H", len(dns_query)) + dns_query
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(canonical_ip, port),
                    timeout=timeout,
                )
                writer.write(tcp_payload)
                await writer.drain()
                raw_len = await asyncio.wait_for(reader.read(2), timeout=timeout)
                if len(raw_len) < 2:
                    writer.close()
                    return None
                resp_len = struct.unpack("!H", raw_len)[0]
                resp = await asyncio.wait_for(reader.read(resp_len), timeout=timeout)
                writer.close()

            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            if not resp or len(resp) < 4:
                return None

            # Verify Transaction ID match and QR bit (Flags & 0x8000)
            res_id = resp[:2]
            flags = struct.unpack("!H", resp[2:4])[0]
            is_response = (flags & 0x8000) != 0

            if res_id == b"\x12\x34" and is_response:
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="dns",
                    service_name="DNS Name Server",
                    product="DNS Server",
                    vendor="RFC 1035 Standard",
                    banner=f"DNS Standard Response (Flags: {hex(flags)})",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class DotServiceRecognizer(BaseServiceRecognizer):
    """DNS-over-TLS (DoT) recognizer."""

    protocol_id = "dot"
    service_name = "DNS-over-TLS (DoT)"
    default_ports = [853]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        tls_res = await ServiceTLSProber.probe_direct_tls(
            host=host,
            port=port,
            timeout=timeout,
            alpn_protocols=["dot"],
            sni=sni,
        )
        if not tls_res.tls_negotiated:
            return None

        return ServiceObservation(
            asset_id=f"service:{canonical_ip}:{port}/{transport}",
            target=host,
            canonical_ip=canonical_ip,
            port=port,
            transport=transport,
            protocol="dot",
            service_name="DNS-over-TLS (DoT)",
            product="DoT Resolver",
            banner=f"TLS Encrypted DNS (ALPN: {tls_res.alpn_selected or 'none'})",
            state=ServiceState.IDENTIFIED,
            confidence=ServiceConfidence.CONFIRMED if tls_res.alpn_selected == "dot" else ServiceConfidence.HIGH,
            confidence_score=1.0 if tls_res.alpn_selected == "dot" else 0.85,
            detection_method=RecognitionMethod.TLS_ALPN if tls_res.alpn_selected else RecognitionMethod.NATIVE_PROBE,
            tls_observed=True,
            tls_version=tls_res.tls_version,
            alpn_selected=tls_res.alpn_selected,
            cert_fingerprint=tls_res.cert_fingerprint_sha256,
            rtt_ms=tls_res.rtt_ms,
            tool_id="native_prober",
            execution_id=exec_id,
        )


class DohServiceRecognizer(BaseServiceRecognizer):
    """DNS-over-HTTPS (DoH) recognizer."""

    protocol_id = "doh"
    service_name = "DNS-over-HTTPS (DoH)"
    default_ports = [443]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        # Non-destructive test against /dns-query endpoint
        req_host = sni or host
        ssl_ctx = ServiceTLSProber._create_ssl_context()
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port, ssl=ssl_ctx, server_hostname=req_host),
                timeout=timeout,
            )
            # Query /dns-query with accept application/dns-message
            req = (
                f"GET /dns-query?name=example.com&type=A HTTP/1.1\r\n"
                f"Host: {req_host}\r\n"
                f"Accept: application/dns-message\r\n"
                f"Connection: close\r\n\r\n"
            ).encode("utf-8")
            writer.write(req)
            await writer.drain()

            raw_resp = await asyncio.wait_for(reader.read(2048), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not raw_resp:
                return None

            resp_str = raw_resp.decode("latin-1", errors="replace")
            if "application/dns-message" in resp_str or "application/dns-json" in resp_str:
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="doh",
                    service_name="DNS-over-HTTPS (DoH)",
                    product="DoH Resolver",
                    banner="DNS over HTTPS RFC 8484 Endpoint",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    tls_observed=True,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class SmbServiceRecognizer(BaseServiceRecognizer):
    """SMB service recognizer sending standard SMB2/3 Negotiate Protocol request."""

    protocol_id = "smb"
    service_name = "SMB File Sharing"
    default_ports = [445, 139]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        # SMB2 Negotiate Protocol Request
        # NetBIOS header (4 bytes: 0x00 + 3 bytes length = 0x000044)
        netbios_hdr = b"\x00\x00\x00\x44"
        # SMB2 Header: \xfeSMB, Command 0x0000 (Negotiate)
        smb2_hdr = (
            b"\xfeSMB"  # Protocol ID
            b"\x40\x00"  # StructureSize (64)
            b"\x00\x00"  # CreditCharge
            b"\x00\x00\x00\x00"  # Status
            b"\x00\x00"  # Command: Negotiate
            b"\x01\x00"  # CreditsRequested
            b"\x00\x00\x00\x00"  # Flags
            b"\x00\x00\x00\x00"  # NextCommand
            b"\x00\x00\x00\x00\x00\x00\x00\x00"  # MessageId
            b"\x00\x00\x00\x00"  # ProcessId
            b"\x00\x00\x00\x00"  # TreeId
            b"\x00\x00\x00\x00\x00\x00\x00\x00"  # SessionId
            b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"  # Signature
        )
        # Negotiate Body (StructureSize 36, DialectCount 2, SecurityMode 1)
        neg_body = (
            b"\x24\x00"  # StructureSize 36
            b"\x02\x00"  # DialectCount (2)
            b"\x01\x00"  # SecurityMode (Signing Enabled)
            b"\x00\x00"  # Reserved
            b"\x00\x00\x00\x00"  # Capabilities
            b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"  # ClientGuid
            b"\x00\x00\x00\x00\x00\x00\x00\x00"  # ClientStartTime
            b"\x02\x02"  # Dialect: SMB 2.0.2
            b"\x10\x02"  # Dialect: SMB 2.1
        )
        payload = netbios_hdr + smb2_hdr + neg_body

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(payload)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(256), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp or len(resp) < 8:
                return None

            # Check for \xfeSMB (SMB2/3) or \xffSMB (SMB1)
            is_smb = b"\xfeSMB" in resp or b"\xffSMB" in resp
            if is_smb:
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="smb",
                    service_name="SMB File Sharing",
                    product="Microsoft Windows SMB / Samba",
                    vendor="Microsoft Corporation / Samba Team",
                    banner="SMB2/3 Negotiate Protocol Response",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class LdapServiceRecognizer(BaseServiceRecognizer):
    """LDAP directory service recognizer querying Root DSE via BER."""

    protocol_id = "ldap"
    service_name = "LDAP Directory Service"
    default_ports = [389]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        # BER encoded LDAP SearchRequest for Root DSE
        ldap_req = (
            b"\x30\x25\x02\x01\x01\x63\x20\x04\x00\x0a\x01\x00\x0a\x01\x00"
            b"\x02\x01\x00\x02\x01\x00\x01\x01\x00\x87\x0b\x6f\x62\x6a\x65"
            b"\x63\x74\x63\x6c\x61\x73\x73\x30\x00"
        )
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(ldap_req)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(512), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp or len(resp) < 7:
                return None

            # BER Sequence 0x30, MessageID 0x02 0x01 0x01
            if resp[0] == 0x30 and resp[2:5] == b"\x02\x01\x01":
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="ldap",
                    service_name="LDAP Directory Service",
                    product="LDAP Server",
                    vendor="OpenLDAP / Active Directory",
                    banner="LDAP Root DSE Response",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class LdapsServiceRecognizer(BaseServiceRecognizer):
    """LDAPS secure directory service recognizer using direct TLS."""

    protocol_id = "ldaps"
    service_name = "LDAPS Directory Service"
    default_ports = [636]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        tls_res = await ServiceTLSProber.probe_direct_tls(host=host, port=port, timeout=timeout, sni=sni)
        if not tls_res.tls_negotiated:
            return None

        return ServiceObservation(
            asset_id=f"service:{canonical_ip}:{port}/{transport}",
            target=host,
            canonical_ip=canonical_ip,
            port=port,
            transport=transport,
            protocol="ldaps",
            service_name="LDAPS Directory Service",
            product="LDAPS Server",
            banner=f"TLS Encrypted LDAP ({tls_res.tls_version or 'TLS'})",
            state=ServiceState.IDENTIFIED,
            confidence=ServiceConfidence.HIGH,
            confidence_score=0.85,
            detection_method=RecognitionMethod.NATIVE_PROBE,
            tls_observed=True,
            tls_version=tls_res.tls_version,
            cert_fingerprint=tls_res.cert_fingerprint_sha256,
            rtt_ms=tls_res.rtt_ms,
            tool_id="native_prober",
            execution_id=exec_id,
        )


class MysqlServiceRecognizer(BaseServiceRecognizer):
    """MySQL / MariaDB service recognizer parsing Initial Handshake packet."""

    protocol_id = "mysql"
    service_name = "MySQL Database"
    default_ports = [3306]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            # MySQL sends handshake packet immediately upon TCP connect
            raw = await asyncio.wait_for(reader.read(512), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not raw or len(raw) < 5:
                return None

            # Bytes 0-2: length, Byte 3: seq (0), Byte 4: protocol version (10 = 0x0a)
            seq = raw[3]
            proto_ver = raw[4]

            if seq != 0 or proto_ver not in (10, 9):
                return None

            # Null-terminated server version string follows byte 4
            null_pos = raw.find(b"\x00", 5)
            version_str = raw[5:null_pos].decode("latin-1", errors="replace") if null_pos > 5 else "unknown"

            product = "MySQL"
            vendor = "Oracle Corporation"
            if "mariadb" in version_str.lower():
                product = "MariaDB"
                vendor = "MariaDB Foundation"

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="mysql",
                service_name="MySQL Database",
                product=product,
                vendor=vendor,
                version_hint=version_str,
                banner=f"MySQL Handshake (Protocol {proto_ver}, Server {version_str})",
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED,
                confidence_score=1.0,
                detection_method=RecognitionMethod.NATIVE_PROBE,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
                raw_evidence={"protocol_version": proto_ver, "server_version": version_str},
            )
        except Exception:
            return None


class PostgresqlServiceRecognizer(BaseServiceRecognizer):
    """PostgreSQL recognizer using non-destructive SSLRequest probe."""

    protocol_id = "postgresql"
    service_name = "PostgreSQL Database"
    default_ports = [5432]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        # SSLRequest packet: length (8 bytes) + code 80877103
        ssl_req = b"\x00\x00\x00\x08\x04\xd2\x16\x2f"

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(ssl_req)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(16), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp:
                return None

            # Server responds with 'S' (SSL supported) or 'N' (SSL not supported)
            if resp in (b"S", b"N"):
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="postgresql",
                    service_name="PostgreSQL Database",
                    product="PostgreSQL",
                    vendor="PostgreSQL Global Development Group",
                    banner=f"PostgreSQL SSLRequest Answer: {resp.decode('ascii')}",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                    raw_evidence={"ssl_supported": resp == b"S"},
                )
            return None
        except Exception:
            return None


class MssqlServiceRecognizer(BaseServiceRecognizer):
    """Microsoft SQL Server recognizer using TDS Pre-Login probe."""

    protocol_id = "mssql"
    service_name = "Microsoft SQL Server"
    default_ports = [1433]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        # TDS Pre-Login packet
        # Header (8 bytes): type 0x12 (Pre-Login), status 0x01 (EOM), length 0x002f
        tds_prelogin = (
            b"\x12\x01\x00\x2f\x00\x00\x01\x00"
            b"\x00\x00\x1a\x00\x06"
            b"\x01\x00\x20\x00\x01"
            b"\x02\x00\x21\x00\x01"
            b"\x03\x00\x22\x00\x04"
            b"\x04\x00\x26\x00\x01"
            b"\xff"
            b"\x09\x00\x00\x00\x00\x00"
            b"\x01"
            b"\x00"
            b"\x00\x00\x00\x00"
            b"\x00"
        )
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(tds_prelogin)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(256), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp or len(resp) < 8:
                return None

            # TDS response header byte 0 is 0x04 (Tabular data) or 0x12 (Pre-login response)
            if resp[0] in (0x04, 0x12) and resp[1] in (0x01, 0x00):
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="mssql",
                    service_name="Microsoft SQL Server",
                    product="Microsoft SQL Server",
                    vendor="Microsoft Corporation",
                    banner="TDS Pre-Login Handshake Response",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class RedisServiceRecognizer(BaseServiceRecognizer):
    """Redis key-value store recognizer using non-destructive PING probe."""

    protocol_id = "redis"
    service_name = "Redis In-Memory Database"
    default_ports = [6379]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(b"PING\r\n")
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(256), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp:
                return None

            resp_str = resp.decode("latin-1", errors="replace").strip()
            # Redis answers +PONG or -NOAUTH Authentication required or -DENIED
            is_redis = (
                resp_str.startswith("+PONG")
                or resp_str.startswith("-NOAUTH")
                or "-err unknown command" in resp_str.lower()
                or "redis" in resp_str.lower()
            )

            if is_redis:
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="redis",
                    service_name="Redis In-Memory Database",
                    product="Redis",
                    vendor="Redis Ltd",
                    banner=resp_str[:256],
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                    raw_evidence={"ping_response": resp_str},
                )
            return None
        except Exception:
            return None


class MongodbServiceRecognizer(BaseServiceRecognizer):
    """MongoDB recognizer sending non-destructive OP_MSG isMaster/hello probe."""

    protocol_id = "mongodb"
    service_name = "MongoDB Document Store"
    default_ports = [27017]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        # OP_MSG containing { "isMaster": 1 }
        # Header (16 bytes): msgLen, reqID, respTo, opCode 2013 (0xdd 0x07 0x00 0x00)
        # Body: flags (4 bytes = 0), section 0 (1 byte = 0), BSON doc
        bson_body = (
            b"\x13\x00\x00\x00"  # doc len (19 bytes)
            b"\x10isMaster\x00\x01\x00\x00\x00"  # int32 isMaster = 1
            b"\x00"  # doc terminator
        )
        section = b"\x00" + bson_body
        flags = b"\x00\x00\x00\x00"
        op_code = b"\xdd\x07\x00\x00"  # OP_MSG = 2013
        req_id = b"\x01\x00\x00\x00"
        resp_to = b"\x00\x00\x00\x00"
        total_len = 16 + len(flags) + len(section)
        hdr = struct.pack("<I", total_len) + req_id + resp_to + op_code
        payload = hdr + flags + section

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(payload)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(512), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp or len(resp) < 16:
                return None

            # Check opCode in header (bytes 12-16)
            resp_op = struct.unpack("<I", resp[12:16])[0]
            # 2013 is OP_MSG, 1 is OP_REPLY
            if resp_op in (2013, 1) or b"ismaster" in resp.lower() or b"iswritableprimary" in resp.lower():
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="mongodb",
                    service_name="MongoDB Document Store",
                    product="MongoDB",
                    vendor="MongoDB Inc.",
                    banner="MongoDB Wire Protocol Response (OP_MSG)",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class ElasticsearchServiceRecognizer(BaseServiceRecognizer):
    """Elasticsearch / OpenSearch recognizer querying JSON cluster information."""

    protocol_id = "elasticsearch"
    service_name = "Elasticsearch Cluster"
    default_ports = [9200]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        req_host = sni or host
        req = (
            f"GET / HTTP/1.1\r\n"
            f"Host: {req_host}\r\n"
            f"Accept: application/json\r\n"
            f"Connection: close\r\n\r\n"
        ).encode("utf-8")

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(req)
            await writer.drain()

            raw_resp = await asyncio.wait_for(reader.read(4096), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not raw_resp:
                return None

            resp_str = raw_resp.decode("latin-1", errors="replace")
            low = resp_str.lower()

            if "opensearch" in low:
                # OpenSearch detected
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="opensearch",
                    service_name="OpenSearch Cluster",
                    product="OpenSearch",
                    vendor="OpenSearch Project / AWS",
                    banner="OpenSearch Cluster Node Info",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            elif "tagline" in low and ("you know, for search" in low or "elasticsearch" in low):
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="elasticsearch",
                    service_name="Elasticsearch Cluster",
                    product="Elasticsearch",
                    vendor="Elastic",
                    banner="Elasticsearch Node Info",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class KubernetesApiServiceRecognizer(BaseServiceRecognizer):
    """Kubernetes API Server recognizer checking /version or /livez."""

    protocol_id = "k8s_api"
    service_name = "Kubernetes API Server"
    default_ports = [6443, 8443]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        req_host = sni or host
        ssl_ctx = ServiceTLSProber._create_ssl_context()
        start = time.perf_counter()

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port, ssl=ssl_ctx, server_hostname=req_host),
                timeout=timeout,
            )
            req = (
                f"GET /version HTTP/1.1\r\n"
                f"Host: {req_host}\r\n"
                f"Accept: application/json\r\n"
                f"Connection: close\r\n\r\n"
            ).encode("utf-8")
            writer.write(req)
            await writer.drain()

            raw = await asyncio.wait_for(reader.read(2048), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not raw:
                return None

            resp_str = raw.decode("latin-1", errors="replace")
            low = resp_str.lower()
            if "gitversion" in low or ("kubernetes" in low and ("unauthorized" in low or "forbidden" in low)):
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="k8s_api",
                    service_name="Kubernetes API Server",
                    product="Kubernetes",
                    vendor="Cloud Native Computing Foundation (CNCF)",
                    banner="Kubernetes API Server Endpoint",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    tls_observed=True,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class RpcServiceRecognizer(BaseServiceRecognizer):
    """ONC RPC / Portmapper recognizer sending RPC NULL Call."""

    protocol_id = "rpc"
    service_name = "ONC RPC Portmapper"
    default_ports = [111]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        # RPC NULL call: Program 100000 (Portmapper), Version 2, Procedure 0
        rpc_call = (
            b"\x80\x00\x00\x28"  # Record marking (last fragment, length 40)
            b"\x12\x34\x56\x78"  # XID
            b"\x00\x00\x00\x00"  # Message Type: CALL (0)
            b"\x00\x00\x00\x02"  # RPC Version: 2
            b"\x00\x01\x86\xa0"  # Program: 100000 (Portmap)
            b"\x00\x00\x00\x02"  # Version: 2
            b"\x00\x00\x00\x00"  # Procedure: 0 (NULL)
            b"\x00\x00\x00\x00\x00\x00\x00\x00"  # Cred: AUTH_NONE
            b"\x00\x00\x00\x00\x00\x00\x00\x00"  # Verf: AUTH_NONE
        )

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(rpc_call)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(256), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp or len(resp) < 24:
                return None

            # XID match in RPC reply (skip 4-byte record marker for TCP)
            xid = resp[4:8]
            msg_type = struct.unpack("!I", resp[8:12])[0]
            reply_state = struct.unpack("!I", resp[12:16])[0]

            if xid == b"\x12\x34\x56\x78" and msg_type == 1 and reply_state == 0:
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="rpc",
                    service_name="ONC RPC Portmapper",
                    product="ONC RPC Portmapper",
                    vendor="Sun / Linux IETF",
                    banner="ONC RPC NULL Call Reply (MSG_ACCEPTED)",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class MqttServiceRecognizer(BaseServiceRecognizer):
    """MQTT broker recognizer sending standard CONNECT packet."""

    protocol_id = "mqtt"
    service_name = "MQTT Message Broker"
    default_ports = [1883]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        # MQTT 3.1.1 CONNECT packet
        mqtt_connect = (
            b"\x10\x12"  # CONNECT packet, remaining length 18
            b"\x00\x04MQTT"  # Protocol Name
            b"\x04"  # Protocol Level 4 (3.1.1)
            b"\x02"  # Connect Flags (Clean Session)
            b"\x00\x3c"  # Keep Alive (60s)
            b"\x00\x06reconx"  # Client ID
        )

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(mqtt_connect)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(64), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp or len(resp) < 4:
                return None

            # CONNACK starts with 0x20 and length 0x02
            if resp[0] == 0x20 and resp[1] == 0x02:
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="mqtt",
                    service_name="MQTT Message Broker",
                    product="MQTT Broker",
                    vendor="Eclipse Mosquitto / HiveMQ / EMQX",
                    banner="MQTT CONNACK Response",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class AmqpServiceRecognizer(BaseServiceRecognizer):
    """AMQP message broker recognizer sending AMQP protocol header."""

    protocol_id = "amqp"
    service_name = "AMQP Message Broker"
    default_ports = [5672]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        amqp_hdr = b"AMQP\x00\x00\x09\x01"  # AMQP 0-9-1 header

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(amqp_hdr)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(256), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp:
                return None

            # AMQP responds with AMQP header or Connection.Start frame (byte 0 is 0x01)
            if resp.startswith(b"AMQP") or (len(resp) > 7 and resp[0] == 0x01 and b"RabbitMQ" in resp):
                return ServiceObservation(
                    asset_id=f"service:{canonical_ip}:{port}/{transport}",
                    target=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    protocol="amqp",
                    service_name="AMQP Message Broker",
                    product="RabbitMQ / AMQP Broker",
                    vendor="VMware / OASIS",
                    banner="AMQP Connection Start Handshake",
                    state=ServiceState.IDENTIFIED,
                    confidence=ServiceConfidence.CONFIRMED,
                    confidence_score=1.0,
                    detection_method=RecognitionMethod.NATIVE_PROBE,
                    rtt_ms=elapsed_ms,
                    tool_id="native_prober",
                    execution_id=exec_id,
                )
            return None
        except Exception:
            return None


class SipServiceRecognizer(BaseServiceRecognizer):
    """SIP telephony recognizer sending non-destructive OPTIONS request."""

    protocol_id = "sip"
    service_name = "SIP Telephony Server"
    default_ports = [5060]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        req_host = sni or host
        sip_msg = (
            f"OPTIONS sip:{req_host} SIP/2.0\r\n"
            f"Via: SIP/2.0/TCP reconx.local:5060;branch=z9hG4bK-reconx\r\n"
            f"Max-Forwards: 70\r\n"
            f"From: <sip:probe@reconx.local>;tag=reconx-tag\r\n"
            f"To: <sip:{req_host}>\r\n"
            f"Call-ID: {uuid.uuid4().hex}@reconx.local\r\n"
            f"CSeq: 1 OPTIONS\r\n"
            f"Content-Length: 0\r\n\r\n"
        ).encode("utf-8")

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            writer.write(sip_msg)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(1024), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not resp or not resp.startswith(b"SIP/2.0"):
                return None

            banner_str = resp.decode("latin-1", errors="replace").split("\r\n")[0]
            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="sip",
                service_name="SIP Telephony Server",
                product="SIP Server",
                vendor="Asterisk / FreeSWITCH / Cisco",
                banner=banner_str[:256],
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED,
                confidence_score=1.0,
                detection_method=RecognitionMethod.NATIVE_PROBE,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
            )
        except Exception:
            return None


class SnmpServiceRecognizer(BaseServiceRecognizer):
    """SNMP agent recognizer (opt-in safe read-only UDP probe)."""

    protocol_id = "snmp"
    service_name = "SNMP Agent"
    default_ports = [161]

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "udp",
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        # SNMPv2c GetRequest for OID 1.3.6.1.2.1.1.1.0 (sysDescr) with community 'public'
        snmp_packet = (
            b"\x30\x26\x02\x01\x01\x04\x06\x70\x75\x62\x6c\x69\x63"
            b"\xa0\x19\x02\x04\x12\x34\x56\x78\x02\x01\x00\x02\x01\x00"
            b"\x30\x0b\x30\x09\x06\x05\x2b\x06\x01\x02\x01\x05\x00"
        )
        try:
            loop = asyncio.get_running_loop()
            sock = socket.socket(socket.AF_INET if ":" not in canonical_ip else socket.AF_INET6, socket.SOCK_DGRAM)
            sock.setblocking(False)
            sock.sendto(snmp_packet, (canonical_ip, port))
            resp, _ = await asyncio.wait_for(loop.sock_recvfrom(sock, 1024), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            sock.close()

            if not resp or resp[0] != 0x30:
                return None

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="snmp",
                service_name="SNMP Agent",
                product="SNMP Agent",
                vendor="IETF RFC 1157 / Net-SNMP",
                banner="SNMP GetResponse PDU",
                state=ServiceState.IDENTIFIED,
                confidence=ServiceConfidence.CONFIRMED,
                confidence_score=1.0,
                detection_method=RecognitionMethod.NATIVE_PROBE,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
            )
        except Exception:
            return None


class GenericBannerRecognizer:
    """Fallback probe for unmapped or non-standard ports inspecting unsolicited greetings."""

    @classmethod
    async def probe(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        timeout: float = 2.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> Optional[ServiceObservation]:
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            # 1. Wait briefly for an unsolicited server banner
            raw_banner = b""
            try:
                raw_banner = await asyncio.wait_for(reader.read(512), timeout=1.0)
            except asyncio.TimeoutError:
                pass

            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()

            if not raw_banner:
                return None

            banner_text = raw_banner.decode("latin-1", errors="replace").strip()

            # Check if banner matches recognizable patterns
            if banner_text.startswith("SSH-"):
                return await SshServiceRecognizer.probe(host, canonical_ip, port, transport, timeout, exec_id, sni)
            if banner_text.startswith("220 "):
                return await SmtpServiceRecognizer.probe(host, canonical_ip, port, transport, timeout, exec_id, sni)
            if banner_text.startswith("* OK "):
                return await ImapServiceRecognizer.probe(host, canonical_ip, port, transport, timeout, exec_id, sni)
            if banner_text.startswith("+OK "):
                return await Pop3ServiceRecognizer.probe(host, canonical_ip, port, transport, timeout, exec_id, sni)
            if banner_text.startswith("RFB "):
                return await VncServiceRecognizer.probe(host, canonical_ip, port, transport, timeout, exec_id, sni)

            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol="unknown",
                service_name="Unknown TCP Service",
                banner=banner_text[:512],
                state=ServiceState.UNKNOWN,
                confidence=ServiceConfidence.LOW,
                confidence_score=0.35,
                detection_method=RecognitionMethod.BANNER_PARSED,
                rtt_ms=elapsed_ms,
                tool_id="native_prober",
                execution_id=exec_id,
            )
        except Exception:
            return None


class NativeServiceProber:
    """
    Master Dispatcher for Native Protocol Recognizers.
    Coordinates targeted protocol testing, port-to-protocol hints, and fallback cascades.
    """

    RECOGNIZER_MAP: dict[str, type[BaseServiceRecognizer]] = {
        "http": HttpServiceRecognizer,
        "https": HttpsServiceRecognizer,
        "ssh": SshServiceRecognizer,
        "telnet": TelnetServiceRecognizer,
        "rdp": RdpServiceRecognizer,
        "vnc": VncServiceRecognizer,
        "ftp": FtpServiceRecognizer,
        "ftps": FtpsServiceRecognizer,
        "smtp": SmtpServiceRecognizer,
        "smtps": SmtpsServiceRecognizer,
        "submission": SmtpServiceRecognizer,
        "imap": ImapServiceRecognizer,
        "pop3": Pop3ServiceRecognizer,
        "dns": DnsServiceRecognizer,
        "dot": DotServiceRecognizer,
        "doh": DohServiceRecognizer,
        "smb": SmbServiceRecognizer,
        "ldap": LdapServiceRecognizer,
        "ldaps": LdapsServiceRecognizer,
        "mysql": MysqlServiceRecognizer,
        "postgresql": PostgresqlServiceRecognizer,
        "mssql": MssqlServiceRecognizer,
        "redis": RedisServiceRecognizer,
        "mongodb": MongodbServiceRecognizer,
        "elasticsearch": ElasticsearchServiceRecognizer,
        "opensearch": ElasticsearchServiceRecognizer,
        "k8s_api": KubernetesApiServiceRecognizer,
        "rpc": RpcServiceRecognizer,
        "mqtt": MqttServiceRecognizer,
        "amqp": AmqpServiceRecognizer,
        "sip": SipServiceRecognizer,
        "snmp": SnmpServiceRecognizer,
    }

    @classmethod
    async def probe_service(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        transport: str = "tcp",
        protocol_hint: Optional[str] = None,
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
        sni: Optional[str] = None,
    ) -> ServiceObservation:
        """
        Identify service operating behind an open port.
        A port number alone is never treated as proof of a service.
        """
        exec_id = execution_id or f"exec-{uuid.uuid4().hex[:8]}"

        # 1. If explicit protocol is specified, probe that recognizer first
        if protocol_hint and protocol_hint.lower() in cls.RECOGNIZER_MAP:
            recognizer_cls = cls.RECOGNIZER_MAP[protocol_hint.lower()]
            obs = await recognizer_cls.probe(
                host=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                timeout=timeout,
                execution_id=exec_id,
                sni=sni,
            )
            if obs:
                return obs

        # 2. Check catalogue for protocols commonly associated with this port
        port_protos = ProtocolCatalogueRegistry.get_by_port(port)
        for proto_entry in port_protos:
            if proto_entry.id in cls.RECOGNIZER_MAP:
                recognizer_cls = cls.RECOGNIZER_MAP[proto_entry.id]
                obs = await recognizer_cls.probe(
                    host=host,
                    canonical_ip=canonical_ip,
                    port=port,
                    transport=transport,
                    timeout=timeout,
                    execution_id=exec_id,
                    sni=sni,
                )
                if obs:
                    return obs

        # 3. Always attempt non-intrusive HTTP probe as web services frequently run on arbitrary ports
        if port not in (80, 443):
            obs = await HttpServiceRecognizer.probe(
                host=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                timeout=timeout,
                execution_id=exec_id,
                sni=sni,
            )
            if obs:
                return obs

        # 4. Attempt generic banner grab and unsolicited greeting inspection
        obs = await GenericBannerRecognizer.probe(
            host=host,
            canonical_ip=canonical_ip,
            port=port,
            transport=transport,
            timeout=timeout,
            execution_id=exec_id,
            sni=sni,
        )
        if obs:
            return obs

        # 5. Fallback: If port is catalogued but did not respond with protocol handshake,
        # return PROBABLE state with LOW confidence (0.35) and explicitly state detection method as PORT_INFERRED.
        if port_protos:
            primary_candidate = port_protos[0]
            return ServiceObservation(
                asset_id=f"service:{canonical_ip}:{port}/{transport}",
                target=host,
                canonical_ip=canonical_ip,
                port=port,
                transport=transport,
                protocol=primary_candidate.id,
                service_name=primary_candidate.name,
                state=ServiceState.PROBABLE,
                confidence=ServiceConfidence.LOW,
                confidence_score=0.35,
                detection_method=RecognitionMethod.PORT_INFERRED,
                tool_id="native_prober",
                execution_id=exec_id,
                banner=None,
            )

        # 6. Completely unknown service
        return ServiceObservation(
            asset_id=f"service:{canonical_ip}:{port}/{transport}",
            target=host,
            canonical_ip=canonical_ip,
            port=port,
            transport=transport,
            protocol="unknown",
            service_name="Unknown Service",
            state=ServiceState.UNKNOWN,
            confidence=ServiceConfidence.UNKNOWN,
            confidence_score=0.10,
            detection_method=RecognitionMethod.PORT_INFERRED,
            tool_id="native_prober",
            execution_id=exec_id,
        )
