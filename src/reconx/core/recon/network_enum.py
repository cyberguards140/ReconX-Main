"""ReconX Network Enumeration Subsystem.

Enumerates live hosts, open ports, protocols, service banners, versions,
and network response characteristics for authorized targets.
"""

from __future__ import annotations

import asyncio
import logging
import socket
import time
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("reconx.core.recon.network_enum")

COMMON_PORTS = [
    21, 22, 23, 25, 53, 80, 110, 111, 135, 139, 143, 443, 445, 993, 995,
    1433, 1521, 2049, 3000, 3306, 3389, 5000, 5432, 5900, 6379, 8000,
    8080, 8443, 8888, 9000, 9200, 11211, 27017,
]


class NetworkEnumerationEngine:
    """Provides high-speed local network and service enumeration."""

    @classmethod
    async def check_host_live(cls, host: str, timeout: float = 2.0) -> dict[str, Any]:
        """Check if target host resolves and responds on common ports."""
        start_time = time.monotonic()
        clean_host = host.strip("[]").strip()

        # Probe ports 80, 443, 22, 53 for immediate liveliness confirmation
        probe_ports = [80, 443, 22, 53]
        is_live = False
        responsive_port = None

        for p in probe_ports:
            try:
                _, writer = await asyncio.wait_for(
                    asyncio.open_connection(clean_host, p),
                    timeout=timeout / len(probe_ports),
                )
                writer.close()
                await writer.wait_closed()
                is_live = True
                responsive_port = p
                break
            except Exception:
                continue

        rtt_ms = round((time.monotonic() - start_time) * 1000, 2)
        return {
            "host": clean_host,
            "is_live": is_live,
            "tested_ports": probe_ports,
            "first_responsive_port": responsive_port,
            "rtt_ms": rtt_ms,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    async def probe_port(
        cls,
        host: str,
        port: int,
        timeout: float = 1.5,
    ) -> dict[str, Any] | None:
        """Probe an individual port and grab initial banner."""
        safe_timeout = min(max(0.1, timeout), 3.0)
        start = time.monotonic()
        writer = None
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port),
                timeout=safe_timeout,
            )
        except asyncio.CancelledError:
            raise
        except Exception:
            return None

        banner = ""
        try:
            # Send generic probe or HTTP GET if web port
            if port in (80, 8080, 3000, 5000, 8000):
                writer.write(b"HEAD / HTTP/1.0\r\nHost: " + host.encode() + b"\r\n\r\n")
                await writer.drain()
            elif port in (21, 22, 25, 110):
                # Plain banner usually sent by server on connection
                pass

            raw_data = await asyncio.wait_for(reader.read(1024), timeout=min(safe_timeout, 1.0))
            banner = raw_data.decode("utf-8", errors="replace").strip()
        except asyncio.CancelledError:
            raise
        except Exception:
            pass
        finally:
            if writer:
                writer.close()
                try:
                    await writer.wait_closed()
                except Exception:
                    pass

        duration_ms = round((time.monotonic() - start) * 1000, 2)
        service = cls.infer_service_name(port, banner)

        return {
            "port": port,
            "protocol": "tcp",
            "state": "open",
            "service": service,
            "banner": banner[:256] if banner else None,
            "rtt_ms": duration_ms,
        }

    @classmethod
    async def scan_host_ports(
        cls,
        host: str,
        ports: list[int] | None = None,
        concurrency: int = 20,
        timeout: float = 1.5,
    ) -> dict[str, Any]:
        """Scan a set of ports on a host concurrently with bounded semaphore."""
        target_ports = ports or COMMON_PORTS
        if len(target_ports) > 1000:
            raise ValueError(
                f"Port scan limit exceeded: maximum allowed is 1,000 ports (requested {len(target_ports)})"
            )
        safe_timeout = min(max(0.1, timeout), 3.0)
        sem = asyncio.Semaphore(concurrency)
        open_services: list[dict[str, Any]] = []

        async def _bounded_probe(p: int):
            try:
                async with sem:
                    res = await cls.probe_port(host, p, timeout=safe_timeout)
                    if res:
                        open_services.append(res)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.debug(f"Error probing port {p} on {host}: {e}")

        tasks = [_bounded_probe(p) for p in target_ports]
        try:
            await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            logger.info(f"Port scan of {host} cancelled")
            raise

        open_services.sort(key=lambda x: x["port"])
        return {
            "host": host,
            "scanned_ports_count": len(target_ports),
            "open_ports_count": len(open_services),
            "services": open_services,
            "scanned_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def infer_service_name(port: int, banner: str | None = None) -> str:
        """Infer canonical service name from port and banner strings."""
        if banner:
            b_lower = banner.lower()
            if "ssh" in b_lower:
                return "ssh"
            if "http" in b_lower or "html" in b_lower or "apache" in b_lower or "nginx" in b_lower:
                return "https" if port in (443, 8443) else "http"
            if "ftp" in b_lower:
                return "ftp"
            if "smtp" in b_lower or "postfix" in b_lower or "esmtp" in b_lower:
                return "smtp"
            if "mysql" in b_lower or "mariadb" in b_lower:
                return "mysql"
            if "redis" in b_lower:
                return "redis"

        well_known = {
            21: "ftp",
            22: "ssh",
            23: "telnet",
            25: "smtp",
            53: "dns",
            80: "http",
            110: "pop3",
            143: "imap",
            443: "https",
            445: "smb",
            993: "imaps",
            995: "pop3s",
            1433: "mssql",
            1521: "oracle",
            3000: "http-alt",
            3306: "mysql",
            3389: "rdp",
            5000: "http-alt",
            5432: "postgresql",
            6379: "redis",
            8000: "http-alt",
            8080: "http-proxy",
            8443: "https-alt",
            8888: "http-alt",
            9000: "http-alt",
            9200: "elasticsearch",
            11211: "memcached",
            27017: "mongodb",
        }
        return well_known.get(port, f"service-{port}")
