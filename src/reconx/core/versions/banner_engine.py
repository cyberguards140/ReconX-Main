"""
ReconX Stage 20 — Controlled Banner & Protocol Metadata Collection Engine.
Performs safe, bounded, non-destructive banner collection across network services.
Strictly zero credentials, zero exploitation, zero arbitrary content crawling.
"""

from __future__ import annotations

import asyncio
import logging
import re
import socket
import struct
import time
import uuid
from typing import Any, Optional

from reconx.core.services.tls import ServiceTLSProber
from reconx.core.versions.models import (
    NormalizedVersion,
    ServiceVersionObservation,
    VersionConfidence,
    VersionDisclosureState,
)
from reconx.core.versions.normalizer import VersionNormalizer

logger = logging.getLogger("reconx.core.versions.banner_engine")


class BannerCollectionEngine:
    """Safe, bounded banner and protocol metadata collection engine."""

    MAX_BANNER_LEN: int = 1024
    MAX_RESPONSE_BYTES: int = 4096

    @classmethod
    def redact_sensitive_headers(cls, headers: dict[str, str]) -> dict[str, str]:
        """Redact authentication tokens, session cookies, and internal secret tokens."""
        redacted = {}
        sensitive_keys = ("set-cookie", "cookie", "authorization", "x-api-key", "proxy-authorization")
        for k, v in headers.items():
            if k.lower() in sensitive_keys:
                redacted[k] = "[REDACTED]"
            else:
                redacted[k] = v[:256]
        return redacted

    @classmethod
    async def collect_http_banner(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        use_tls: bool = False,
        timeout: float = 3.0,
        sni: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Execute bounded HEAD request to extract Server and version headers.
        Falls back to bounded GET if HEAD is not allowed.
        """
        req_host = sni or host
        headers: dict[str, str] = {}
        status_line = ""
        raw_body_snippet = ""
        server_header = ""
        powered_by = ""

        head_req = (
            f"HEAD / HTTP/1.1\r\n"
            f"Host: {req_host}\r\n"
            f"User-Agent: ReconX-VersionProbe/1.0\r\n"
            f"Accept: */*\r\n"
            f"Connection: close\r\n\r\n"
        ).encode("latin-1")

        start = time.perf_counter()
        tls_info = None

        try:
            if use_tls:
                ssl_ctx = ServiceTLSProber._create_ssl_context(alpn_protocols=["h2", "http/1.1"])
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(canonical_ip, port, ssl=ssl_ctx, server_hostname=req_host),
                    timeout=timeout,
                )
                ssl_obj = writer.get_extra_info("ssl_object")
                if ssl_obj:
                    tls_info = {
                        "tls_version": ssl_obj.version(),
                        "cipher": ssl_obj.cipher()[0] if ssl_obj.cipher() else None,
                        "alpn": ssl_obj.selected_alpn_protocol(),
                    }
            else:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(canonical_ip, port),
                    timeout=timeout,
                )

            writer.write(head_req)
            await writer.drain()

            raw_resp = await asyncio.wait_for(reader.read(cls.MAX_RESPONSE_BYTES), timeout=timeout)
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            if raw_resp:
                text = raw_resp.decode("latin-1", errors="replace")
                lines = text.split("\r\n")
                status_line = lines[0] if lines else ""

                # If server replied 405 Method Not Allowed, retry once with GET (reading headers only)
                if "405" in status_line:
                    return await cls._collect_http_get_headers(host, canonical_ip, port, use_tls, timeout, req_host)

                for line in lines[1:]:
                    if not line:
                        break  # End of HTTP headers
                    if ":" in line:
                        k, v = line.split(":", 1)
                        clean_k = k.strip().lower()
                        clean_v = v.strip()
                        headers[clean_k] = clean_v
                        if clean_k == "server":
                            server_header = clean_v
                        elif clean_k == "x-powered-by":
                            powered_by = clean_v

            return {
                "status_line": status_line,
                "headers": cls.redact_sensitive_headers(headers),
                "server_header": server_header,
                "powered_by": powered_by,
                "banner": (status_line + (f" | Server: {server_header}" if server_header else ""))[:cls.MAX_BANNER_LEN],
                "rtt_ms": elapsed_ms,
                "tls_info": tls_info,
            }
        except Exception as exc:
            logger.debug(f"HTTP banner collection notice on {host}:{port}: {exc}")
            return {"error": str(exc), "headers": {}}

    @classmethod
    async def _collect_http_get_headers(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        use_tls: bool,
        timeout: float,
        req_host: str,
    ) -> dict[str, Any]:
        """Bounded GET request fallback reading headers only."""
        get_req = (
            f"GET / HTTP/1.1\r\n"
            f"Host: {req_host}\r\n"
            f"User-Agent: ReconX-VersionProbe/1.0\r\n"
            f"Accept: */*\r\n"
            f"Connection: close\r\n\r\n"
        ).encode("latin-1")

        start = time.perf_counter()
        headers: dict[str, str] = {}
        server_header = ""
        powered_by = ""

        try:
            if use_tls:
                ssl_ctx = ServiceTLSProber._create_ssl_context()
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(canonical_ip, port, ssl=ssl_ctx, server_hostname=req_host),
                    timeout=timeout,
                )
            else:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(canonical_ip, port),
                    timeout=timeout,
                )

            writer.write(get_req)
            await writer.drain()

            raw_resp = await asyncio.wait_for(reader.read(cls.MAX_RESPONSE_BYTES), timeout=timeout)
            writer.close()
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            if raw_resp:
                text = raw_resp.decode("latin-1", errors="replace")
                lines = text.split("\r\n")
                status_line = lines[0] if lines else ""
                for line in lines[1:]:
                    if not line:
                        break
                    if ":" in line:
                        k, v = line.split(":", 1)
                        clean_k = k.strip().lower()
                        clean_v = v.strip()
                        headers[clean_k] = clean_v
                        if clean_k == "server":
                            server_header = clean_v
                        elif clean_k == "x-powered-by":
                            powered_by = clean_v

                return {
                    "status_line": status_line,
                    "headers": cls.redact_sensitive_headers(headers),
                    "server_header": server_header,
                    "powered_by": powered_by,
                    "banner": (status_line + (f" | Server: {server_header}" if server_header else ""))[:cls.MAX_BANNER_LEN],
                    "rtt_ms": elapsed_ms,
                }
        except Exception as exc:
            logger.debug(f"HTTP GET fallback notice on {host}:{port}: {exc}")

        return {"headers": {}}

    @classmethod
    async def collect_tcp_greeting_banner(
        cls,
        host: str,
        canonical_ip: str,
        port: int,
        timeout: float = 3.0,
    ) -> dict[str, Any]:
        """Collect initial unsolicited server greeting (SSH, FTP, SMTP, IMAP, POP3, VNC)."""
        start = time.perf_counter()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=timeout,
            )
            raw = await asyncio.wait_for(reader.read(cls.MAX_RESPONSE_BYTES), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

            if not raw:
                return {}

            banner_text = raw.decode("latin-1", errors="replace").strip()
            return {
                "banner": banner_text[:cls.MAX_BANNER_LEN],
                "rtt_ms": elapsed_ms,
                "raw_bytes_len": len(raw),
            }
        except Exception as exc:
            logger.debug(f"TCP greeting banner notice on {host}:{port}: {exc}")
            return {}
