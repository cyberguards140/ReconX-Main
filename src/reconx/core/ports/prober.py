"""
ReconX Stage 18 — Native Asynchronous Socket Prober.
Provides non-privileged, pure-Python TCP connect and UDP probing with bounded concurrency,
safe timeout controls, banner sampling, and RFC-compliant port state normalization.
"""

from __future__ import annotations

import asyncio
import logging
import socket
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from reconx.core.ports.models import (
    HostPortInventory,
    HostState,
    PortObservation,
    PortProtocol,
    PortState,
    ScanTechnique,
)
from reconx.core.ports.normalizer import PortNormalizer

logger = logging.getLogger("reconx.core.ports.prober")

WELL_KNOWN_SERVICES = {
    21: "ftp",
    22: "ssh",
    23: "telnet",
    25: "smtp",
    53: "dns",
    67: "dhcp",
    68: "dhcp",
    69: "tftp",
    80: "http",
    110: "pop3",
    111: "rpcbind",
    123: "ntp",
    135: "msrpc",
    137: "netbios-ns",
    138: "netbios-dgm",
    139: "netbios-ssn",
    143: "imap",
    161: "snmp",
    389: "ldap",
    443: "https",
    445: "microsoft-ds",
    465: "smtps",
    500: "isakmp",
    514: "syslog",
    587: "submission",
    636: "ldaps",
    853: "dns-over-tls",
    993: "imaps",
    995: "pop3s",
    1433: "ms-sql-s",
    1521: "oracle",
    2049: "nfs",
    3000: "http-alt",
    3306: "mysql",
    3389: "ms-wbt-server",
    4500: "ipsec-nat-t",
    5000: "http-alt",
    5060: "sip",
    5432: "postgresql",
    5900: "vnc",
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


class NativeSocketProber:
    """High-performance, unprivileged async port prober."""

    @classmethod
    async def probe_tcp_port(
        cls,
        target: str,
        port: int,
        canonical_ip: str,
        timeout: float = 1.5,
        grab_banner: bool = True,
        execution_id: Optional[str] = None,
    ) -> PortObservation:
        """
        Probe a single TCP port using standard asynchronous TCP 3-way handshake.
        """
        exec_id = execution_id or str(uuid.uuid4())
        safe_timeout = min(max(0.1, timeout), 10.0)
        start_time = time.monotonic()
        writer = None
        state = PortState.UNKNOWN
        reason = None
        banner = None
        service_hint = WELL_KNOWN_SERVICES.get(port)

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(canonical_ip, port),
                timeout=safe_timeout,
            )
            state = PortState.OPEN
            reason = "syn-ack"
            rtt_ms = round((time.monotonic() - start_time) * 1000, 2)

            if grab_banner:
                try:
                    # For HTTP-like ports, issue minimal HEAD request
                    if port in (80, 8080, 8000, 3000, 5000, 8443):
                        writer.write(b"HEAD / HTTP/1.0\r\nHost: " + target.encode() + b"\r\n\r\n")
                        await writer.drain()

                    raw_data = await asyncio.wait_for(reader.read(512), timeout=min(safe_timeout, 1.0))
                    if raw_data:
                        banner = raw_data.decode("utf-8", errors="replace").strip()[:256]
                except Exception:
                    pass

        except ConnectionRefusedError:
            state = PortState.CLOSED
            reason = "conn-refused"
            rtt_ms = round((time.monotonic() - start_time) * 1000, 2)
        except asyncio.TimeoutError:
            state = PortState.FILTERED
            reason = "timeout-no-response"
            rtt_ms = round(safe_timeout * 1000, 2)
        except OSError as e:
            err_msg = str(e).lower()
            if "unreachable" in err_msg:
                state = PortState.HOST_UNREACHABLE
                reason = "host-unreachable"
            else:
                state = PortState.ERROR
                reason = f"os-error: {e}"
            rtt_ms = round((time.monotonic() - start_time) * 1000, 2)
        except Exception as e:
            state = PortState.ERROR
            reason = f"exception: {e}"
            rtt_ms = round((time.monotonic() - start_time) * 1000, 2)
        finally:
            if writer:
                try:
                    writer.close()
                    await writer.wait_closed()
                except Exception:
                    pass

        confidence = 1.0 if state in (PortState.OPEN, PortState.CLOSED) else 0.85

        return PortObservation(
            target=target,
            hostname=target if target != canonical_ip else None,
            canonical_ip=canonical_ip,
            address_family="ipv6" if ":" in canonical_ip else "ipv4",
            protocol=PortProtocol.TCP,
            port=port,
            state=state,
            original_state=reason or state.value,
            reason=reason,
            service_hint=service_hint,
            banner=banner,
            rtt_ms=rtt_ms,
            confidence=confidence,
            tool_id="native_socket",
            tool_version="3.12",
            adapter_version="1.0.0",
            scan_technique=ScanTechnique.NATIVE_SOCKET,
            execution_id=exec_id,
        )

    @classmethod
    async def probe_udp_port(
        cls,
        target: str,
        port: int,
        canonical_ip: str,
        timeout: float = 2.0,
        execution_id: Optional[str] = None,
    ) -> PortObservation:
        """
        Probe a single UDP port.
        Crucial: A lack of response in UDP is classified as open|filtered, never closed!
        """
        exec_id = execution_id or str(uuid.uuid4())
        safe_timeout = min(max(0.2, timeout), 10.0)
        start_time = time.monotonic()
        state = PortState.OPEN_FILTERED
        reason = "udp-no-response"
        service_hint = WELL_KNOWN_SERVICES.get(port)
        banner = None

        # Build protocol payload
        if port == 53:
            # Simple DNS header query for root
            payload = b"\xaa\xaa\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x01"
        elif port == 123:
            # NTP client request
            payload = b"\x1b" + 47 * b"\0"
        else:
            payload = b"\x00\x00"

        loop = asyncio.get_running_loop()

        def _sync_udp_probe() -> tuple[PortState, str, Optional[str]]:
            sock = socket.socket(
                socket.AF_INET6 if ":" in canonical_ip else socket.AF_INET,
                socket.SOCK_DGRAM,
            )
            sock.settimeout(safe_timeout)
            try:
                sock.sendto(payload, (canonical_ip, port))
                data, _ = sock.recvfrom(512)
                if data:
                    return PortState.OPEN, "udp-response-received", data.hex()[:64]
                return PortState.OPEN_FILTERED, "udp-empty-response", None
            except socket.timeout:
                return PortState.OPEN_FILTERED, "udp-timeout-no-response", None
            except ConnectionRefusedError:
                # ICMP port unreachable
                return PortState.CLOSED, "icmp-port-unreachable", None
            except OSError as exc:
                err = str(exc).lower()
                if "unreachable" in err:
                    return PortState.HOST_UNREACHABLE, f"unreachable: {exc}", None
                return PortState.OPEN_FILTERED, f"udp-oserror: {exc}", None
            finally:
                sock.close()

        try:
            state, reason, banner = await loop.run_in_executor(None, _sync_udp_probe)
        except Exception as e:
            state = PortState.ERROR
            reason = f"udp-probe-failed: {e}"

        rtt_ms = round((time.monotonic() - start_time) * 1000, 2)
        confidence = 0.90 if state == PortState.OPEN else (0.85 if state == PortState.CLOSED else 0.50)

        return PortObservation(
            target=target,
            hostname=target if target != canonical_ip else None,
            canonical_ip=canonical_ip,
            address_family="ipv6" if ":" in canonical_ip else "ipv4",
            protocol=PortProtocol.UDP,
            port=port,
            state=state,
            original_state=reason,
            reason=reason,
            service_hint=service_hint,
            banner=banner,
            rtt_ms=rtt_ms,
            confidence=confidence,
            tool_id="native_socket",
            tool_version="3.12",
            adapter_version="1.0.0",
            scan_technique=ScanTechnique.UDP_PROBE,
            execution_id=exec_id,
        )

    @classmethod
    async def scan_host(
        cls,
        target: str,
        canonical_ip: str,
        ports: list[int],
        protocol: PortProtocol = PortProtocol.TCP,
        concurrency: int = 50,
        timeout: float = 1.5,
        execution_id: Optional[str] = None,
    ) -> HostPortInventory:
        """
        Execute concurrent port scan against target host with bounded semaphore.
        """
        exec_id = execution_id or str(uuid.uuid4())
        start_time = time.monotonic()
        sem = asyncio.Semaphore(min(max(1, concurrency), 200))
        observations: list[PortObservation] = []

        async def _probe_with_limit(p: int):
            async with sem:
                if protocol == PortProtocol.UDP:
                    obs = await cls.probe_udp_port(
                        target, p, canonical_ip, timeout=timeout, execution_id=exec_id
                    )
                else:
                    obs = await cls.probe_tcp_port(
                        target, p, canonical_ip, timeout=timeout, execution_id=exec_id
                    )
                observations.append(obs)

        tasks = [_probe_with_limit(p) for p in ports]
        await asyncio.gather(*tasks, return_exceptions=True)

        observations.sort(key=lambda x: x.port)
        open_c = sum(1 for o in observations if o.state == PortState.OPEN)
        closed_c = sum(1 for o in observations if o.state == PortState.CLOSED)
        filtered_c = sum(1 for o in observations if o.state in (PortState.FILTERED, PortState.OPEN_FILTERED))

        host_state = HostState.UP if open_c > 0 or closed_c > 0 else (
            HostState.UNKNOWN if filtered_c > 0 else HostState.DOWN
        )

        duration = round(time.monotonic() - start_time, 2)
        return HostPortInventory(
            target=target,
            canonical_ip=canonical_ip,
            host_state=host_state,
            total_ports_probed=len(ports),
            open_ports_count=open_c,
            closed_ports_count=closed_c,
            filtered_ports_count=filtered_c,
            ports=observations,
            scan_duration_seconds=duration,
            tool_id="native_socket",
            execution_id=exec_id,
        )
