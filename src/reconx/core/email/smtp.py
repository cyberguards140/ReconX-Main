"""
ReconX Stage 16 — SMTP Telemetry & STARTTLS Capability Prober.
Performs minimal, non-intrusive, opt-in SMTP handshakes to inspect STARTTLS advertisement,
supported extensions, and server greetings. Strictly zero relaying or credential testing.
"""

from __future__ import annotations

import asyncio
import logging
import ssl
import time
from typing import Sequence

from reconx.core.email.models import SMTPServerTelemetry

logger = logging.getLogger("reconx.core.email.smtp")


class SMTPTelemetryCollector:
    """Non-intrusive, opt-in SMTP service telemetry prober."""

    def __init__(self, timeout: float = 3.0) -> None:
        self.timeout = timeout

    async def probe_host(
        self,
        host: str,
        ip: str,
        port: int = 25,
        collect_banner: bool = True,
    ) -> SMTPServerTelemetry:
        """
        Probe a single mail server endpoint for STARTTLS support and banner greeting.
        """
        telemetry = SMTPServerTelemetry(
            target_host=host,
            target_ip=ip,
            port=port,
        )

        start_time = time.perf_counter()
        reader: asyncio.StreamReader | None = None
        writer: asyncio.StreamWriter | None = None

        try:
            connect_fut = asyncio.open_connection(ip, port)
            reader, writer = await asyncio.wait_for(connect_fut, timeout=self.timeout)
            telemetry.is_connected = True

            # 1. Read greeting banner
            greeting_line = await asyncio.wait_for(reader.readline(), timeout=self.timeout)
            greeting_str = greeting_line.decode("utf-8", errors="replace").strip()
            if collect_banner:
                telemetry.server_greeting = greeting_str

            # 2. Send EHLO reconx.local
            writer.write(b"EHLO reconx.local\r\n")
            await writer.drain()

            # 3. Read 250 response multiline
            extensions: list[str] = []
            while True:
                line = await asyncio.wait_for(reader.readline(), timeout=self.timeout)
                line_str = line.decode("utf-8", errors="replace").strip()
                if not line_str:
                    break

                if line_str.startswith("250-") or line_str.startswith("250 "):
                    ext = line_str[4:].strip()
                    if ext:
                        extensions.append(ext)
                        if "starttls" in ext.lower():
                            telemetry.starttls_advertised = True
                    if line_str.startswith("250 "):
                        break
                else:
                    break

            telemetry.supported_extensions = extensions

            # 4. If STARTTLS advertised, attempt STARTTLS upgrade to inspect cipher suite
            if telemetry.starttls_advertised and port != 465:
                writer.write(b"STARTTLS\r\n")
                await writer.drain()
                tls_resp = await asyncio.wait_for(reader.readline(), timeout=self.timeout)
                if tls_resp.startswith(b"220"):
                    # Upgrade socket to TLS
                    ssl_ctx = ssl.create_default_context()
                    ssl_ctx.check_hostname = False
                    ssl_ctx.verify_mode = ssl.CERT_NONE

                    loop = asyncio.get_running_loop()
                    transport = writer.transport
                    protocol = transport.get_protocol()
                    new_transport = await loop.start_tls(
                        transport,
                        protocol,
                        ssl_ctx,
                        server_side=False,
                        server_hostname=host,
                    )
                    telemetry.tls_negotiated = True
                    ssl_obj = new_transport.get_extra_info("ssl_object")
                    if ssl_obj:
                        telemetry.tls_version = ssl_obj.version()
                        cipher = ssl_obj.cipher()
                        if cipher:
                            telemetry.cipher_suite = cipher[0]

            # 5. Send QUIT and close
            if writer:
                writer.write(b"QUIT\r\n")
                try:
                    await asyncio.wait_for(writer.drain(), timeout=1.0)
                except Exception:
                    pass

        except asyncio.TimeoutError:
            telemetry.error_message = f"Connection or response timed out after {self.timeout}s."
        except Exception as exc:
            telemetry.error_message = str(exc)
        finally:
            if writer:
                try:
                    writer.close()
                    await writer.wait_closed()
                except Exception:
                    pass
            telemetry.response_time_ms = round((time.perf_counter() - start_time) * 1000, 2)

        return telemetry


# Global singleton instance
smtp_telemetry_collector = SMTPTelemetryCollector()
