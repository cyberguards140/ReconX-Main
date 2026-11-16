import logging
import socket
from typing import Any
from urllib.parse import urljoin, urlsplit

import aiohttp
from aiohttp.abc import AbstractResolver
try:
    from aiohttp.abc import ResolveResult
except ImportError:
    ResolveResult = dict[str, Any]  # type: ignore
try:
    from reconx.core.scope import is_restricted_target_address
except ImportError:
    from horizon.core.security.scope import is_restricted_target_address
from reconx.core.utils.http_client import get_dns_pins, is_private_ip, set_dns_pin

logger = logging.getLogger("reconx.core.utils.http")


def _validate_target_url(
    url: str,
    resolve_dns: bool = True,
    authorized_lab_cidrs: list[str] | None = None,
) -> str:
    """Validate target URL scheme, hostname, IP address, and DNS resolution against SSRF boundaries.

    Returns the clean host if valid, or raises ValueError.
    """
    parsed = urlsplit(url)
    if parsed.scheme.lower() not in ("http", "https"):
        raise ValueError(f"Target URL scheme is unsupported: '{parsed.scheme}' (only http/https permitted)")

    host = parsed.hostname or ""
    if not host:
        raise ValueError("Target host is empty: URL must contain valid hostname")

    clean_host = host.strip("[]").lower()
    if is_restricted_target_address(clean_host, authorized_lab_cidrs=authorized_lab_cidrs) or is_private_ip(
        clean_host, authorized_lab_cidrs=authorized_lab_cidrs
    ):
        raise ValueError(
            f"Target host is restricted: loopback, link-local, and unauthorized private addresses forbidden ({clean_host})"
        )

    # DNS resolution and rebinding check
    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(clean_host, None)
            if not addr_info:
                raise ValueError(f"DNS resolution failed: no addresses returned for {clean_host}")
            for info in addr_info:
                ip_str = info[4][0]
                if is_restricted_target_address(ip_str, authorized_lab_cidrs=authorized_lab_cidrs) or is_private_ip(
                    ip_str, authorized_lab_cidrs=authorized_lab_cidrs
                ):
                    raise ValueError(
                        f"Target host is restricted: DNS resolved to unauthorized private/loopback IP {ip_str}"
                    )
            # Pin the first verified safe IP
            safe_ip = addr_info[0][4][0]
            set_dns_pin(clean_host, safe_ip)
        except socket.gaierror as e:
            # If resolution fails on offline/unreachable host, let connection fail naturally
            logger.debug(f"DNS lookup failed for {clean_host}: {e}")

    return clean_host


class PinnedAiohttpResolver(AbstractResolver):
    """Asynchronous DNS resolver for aiohttp that enforces strict SSRF checks and pins IP addresses to eliminate DNS rebinding."""

    async def resolve(
        self, host: str, port: int = 0, family: int = socket.AF_INET
    ) -> list[ResolveResult]:
        clean_host = host.strip("[]").lower()

        # 1. Reject direct private/restricted host/IP literals immediately
        if is_restricted_target_address(clean_host) or is_private_ip(clean_host):
            raise ValueError(
                f"Target host is restricted: loopback, link-local, and private addresses forbidden ({clean_host})"
            )

        # 2. Check if host already pinned in task-isolated context
        pins = get_dns_pins()
        if clean_host in pins:
            pinned_ip = pins[clean_host]
            if is_restricted_target_address(pinned_ip) or is_private_ip(pinned_ip):
                raise ValueError(
                    f"Target host is restricted: pinned to private/loopback IP {pinned_ip}"
                )
            return [
                {
                    "hostname": host,
                    "host": pinned_ip,
                    "port": port,
                    "family": socket.AF_INET,
                    "proto": socket.IPPROTO_TCP,
                    "flags": 0,
                }
            ]

        # 3. Perform DNS resolution
        try:
            addr_info = socket.getaddrinfo(clean_host, port, family=family, proto=socket.IPPROTO_TCP)
        except socket.gaierror as exc:
            raise OSError(f"DNS resolution failed for {clean_host}: {exc}") from exc

        if not addr_info:
            raise OSError(f"DNS resolution returned no addresses for {clean_host}")

        # 4. Strict validation of every resolved IP
        for entry in addr_info:
            ip_str = entry[4][0]
            if is_restricted_target_address(ip_str) or is_private_ip(ip_str):
                raise ValueError(
                    f"Target host is restricted: DNS resolved to private/loopback IP {ip_str}"
                )

        # 5. Pin the validated safe IP and return it for the socket connection
        safe_ip = addr_info[0][4][0]
        set_dns_pin(clean_host, safe_ip)

        return [
            {
                "hostname": host,
                "host": safe_ip,
                "port": port,
                "family": addr_info[0][0],
                "proto": addr_info[0][1],
                "flags": 0,
            }
        ]

    async def close(self) -> None:
        """Release resolver resources."""
        pass


class HttpClient:
    """Async HTTP client with pre-socket destination validation, socket-level IP pinning, and redirect re-validation."""

    def __init__(self, timeout: int = 10, user_agent: str = "ReconX/3.0.0"):
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.headers = {"User-Agent": user_agent}

    def _create_connector(self) -> aiohttp.TCPConnector:
        """Create a TCP connector backed by PinnedAiohttpResolver to prevent DNS rebinding."""
        return aiohttp.TCPConnector(resolver=PinnedAiohttpResolver())

    async def get(
        self, url: str, params: dict | None = None, max_redirects: int = 5
    ) -> dict[str, Any]:
        current_url = url
        _validate_target_url(current_url)
        try:
            connector = self._create_connector()
            async with aiohttp.ClientSession(
                connector=connector, timeout=self.timeout, headers=self.headers
            ) as session:
                for _ in range(max_redirects + 1):
                    _validate_target_url(current_url)
                    async with session.get(
                        current_url, params=params, allow_redirects=False
                    ) as response:
                        if (
                            response.status in (301, 302, 303, 307, 308)
                            and "Location" in response.headers
                        ):
                            loc = response.headers["Location"]
                            current_url = urljoin(current_url, loc)
                            continue
                        return {
                            "status": response.status,
                            "headers": dict(response.headers),
                            "text": await response.text(),
                            "url": str(response.url),
                        }
                return {"status": 0, "headers": {}, "error": "Too many redirects"}
        except Exception as e:
            if isinstance(e, ValueError):
                raise
            return {"status": 0, "headers": {}, "error": str(e)}

    async def request(
        self,
        method: str,
        url: str,
        headers: dict | None = None,
        data: Any = None,
        max_redirects: int = 5,
    ) -> dict[str, Any]:
        current_url = url
        _validate_target_url(current_url)
        req_headers = dict(self.headers)
        if headers:
            req_headers.update(headers)
        try:
            connector = self._create_connector()
            async with aiohttp.ClientSession(
                connector=connector, timeout=self.timeout, headers=req_headers
            ) as session:
                for _ in range(max_redirects + 1):
                    _validate_target_url(current_url)
                    async with session.request(
                        method, current_url, data=data, allow_redirects=False
                    ) as response:
                        if (
                            response.status in (301, 302, 303, 307, 308)
                            and "Location" in response.headers
                        ):
                            loc = response.headers["Location"]
                            current_url = urljoin(current_url, loc)
                            continue
                        return {
                            "status": response.status,
                            "headers": dict(response.headers),
                            "text": await response.text(),
                            "url": str(response.url),
                        }
                return {"status": 0, "headers": {}, "error": "Too many redirects"}
        except Exception as e:
            if isinstance(e, ValueError):
                raise
            return {"status": 0, "headers": {}, "error": str(e)}

    async def post(
        self, url: str, data: dict | None = None, max_redirects: int = 5
    ) -> dict[str, Any]:
        current_url = url
        _validate_target_url(current_url)
        try:
            connector = self._create_connector()
            async with aiohttp.ClientSession(
                connector=connector, timeout=self.timeout, headers=self.headers
            ) as session:
                for _ in range(max_redirects + 1):
                    _validate_target_url(current_url)
                    async with session.post(
                        current_url, data=data, allow_redirects=False
                    ) as response:
                        if (
                            response.status in (301, 302, 303, 307, 308)
                            and "Location" in response.headers
                        ):
                            loc = response.headers["Location"]
                            current_url = urljoin(current_url, loc)
                            continue
                        return {
                            "status": response.status,
                            "headers": dict(response.headers),
                            "text": await response.text(),
                            "url": str(response.url),
                        }
                return {"status": 0, "headers": {}, "error": "Too many redirects"}
        except Exception as e:
            if isinstance(e, ValueError):
                raise
            return {"status": 0, "headers": {}, "error": str(e)}


SafeHttpClient = HttpClient
