import asyncio
import json
import logging
import os
import re
import socket
import tempfile
import time
from collections.abc import Callable
from typing import Any

import dns.resolver

from reconx.core.jobs.process_manager import ProcessResult
from reconx.core.tools.base import BaseToolAdapter, ToolMetadata
from reconx.core.tools.nuclei_templates import nuclei_template_manager
from reconx.core.tools.wordlist_manager import wordlist_manager

logger = logging.getLogger("reconx.core.tools.adapters")


async def _emit_stream(cb: Callable[[str], None] | None, line: str) -> None:
    """Safely invoke stream callback whether it is sync or async."""
    if not cb:
        return
    try:
        if asyncio.iscoroutinefunction(cb):
            await cb(line)
        else:
            cb(line)
    except Exception as e:
        logger.debug(f"Error in stream callback: {e}")


def _validate_target(target: str) -> str:
    """Validate that target string does not start with hyphens or contain command-injection metacharacters."""
    if not target or not isinstance(target, str):
        raise ValueError("Target must be a non-empty string")
    stripped = target.strip()
    if stripped.startswith("-"):
        raise ValueError(f"Target cannot start with a hyphen to prevent CLI argument injection: {stripped}")
    if any(c in stripped for c in (";", "&", "|", "`", "$", "\n", "\r", "\x00", "'", '"', "<", ">")):
        raise ValueError(f"Target contains illegal command characters: {stripped}")
    return stripped


def _clean_host(target: str) -> str:
    """Strip protocol, port, and trailing paths to return hostname while preventing argument injection."""
    stripped = _validate_target(target)
    cleaned = stripped.replace("http://", "").replace("https://", "").split("/")[0].split(":")[0].strip()
    if cleaned.startswith("-"):
        raise ValueError(f"Target cannot start with a hyphen to prevent CLI argument injection: {cleaned}")
    return cleaned


# ==============================================================================
# 1. SUBFINDER ADAPTER
# ==============================================================================
class SubfinderAdapter(BaseToolAdapter):
    def __init__(self):
        super().__init__(
            ToolMetadata(
                id="subfinder",
                name="Subfinder",
                category="subdomain",
                description="Fast passive subdomain enumeration tool by ProjectDiscovery",
                binary="subfinder",
                install_command=(
                    "go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest"
                ),
                documentation_url="https://github.com/projectdiscovery/subfinder",
                risk_level="safe",
                default_timeout=180,
            )
        )

    def build_command(self, target: str, options: dict[str, Any] | None = None) -> list[str]:
        options = options or {}
        clean_target = _clean_host(target)
        cmd = ["subfinder", "-d", clean_target, "-silent"]
        if options.get("all", True):
            cmd.append("-all")
        return cmd

    async def run(
        self,
        target: str,
        options: dict[str, Any] | None = None,
        timeout: float | None = None,
        on_stdout: Callable[[str], Any] | None = None,
        on_stderr: Callable[[str], Any] | None = None,
    ) -> ProcessResult:
        res = await super().run(target, options, timeout, on_stdout, on_stderr)
        if res.exit_code != 0 or res.timed_out:
            return await self.fallback_execution(target, options or {}, timeout or 30.0, on_stdout, on_stderr)
        return res

    async def fallback_execution(
        self,
        target: str,
        options: dict[str, Any],
        timeout: float,
        on_stdout: Callable[[str], None] | None = None,
        on_stderr: Callable[[str], None] | None = None,
    ) -> ProcessResult:
        """Native Python DNS fallback for subdomains when binary is missing."""
        await _emit_stream(
            on_stdout,
            f"[*] Note: 'subfinder' missing. Running native Python DNS fallback on {target}...\n",
        )

        start_time = time.monotonic()
        clean_target = _clean_host(target)
        common_prefixes = [
            "www",
            "api",
            "mail",
            "dev",
            "staging",
            "admin",
            "test",
            "portal",
            "vpn",
            "auth",
            "login",
            "cdn",
            "cloud",
            "app",
            "corp",
            "webmail",
            "shop",
            "beta",
            "docs",
            "status",
            "git",
            "remote",
            "secure",
        ]

        found: list[str] = [clean_target]
        await _emit_stream(on_stdout, f"{clean_target}\n")

        loop = asyncio.get_running_loop()

        def _resolve(sub: str) -> str | None:
            try:
                socket.gethostbyname(sub)
                return sub
            except (socket.gaierror, socket.herror):
                return None

        tasks = [
            loop.run_in_executor(None, _resolve, f"{p}.{clean_target}") for p in common_prefixes
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for res in results:
            if isinstance(res, str) and res:
                found.append(res)
                await _emit_stream(on_stdout, f"{res}\n")

        output_str = "\n".join(found) + "\n"
        duration = max(0.01, round(time.monotonic() - start_time, 3))
        return ProcessResult(
            command=["python-dns-subdomain-fallback", clean_target],
            exit_code=0,
            stdout=output_str,
            stderr="",
            duration_seconds=duration,
            execution_mode="fallback",
            capability_level="reduced",
            fallback_reason="subfinder binary missing; executed Python DNS resolution fallback",
        )

    def normalize_assets(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        assets = []
        for line in raw_output.splitlines():
            domain = line.strip().lower()
            if domain and "." in domain and not domain.startswith("["):
                assets.append(
                    {
                        "value": domain,
                        "asset_type": "subdomain" if domain != target else "domain",
                        "source": "subfinder",
                    }
                )
        return assets


# ==============================================================================
# 2. DNSX ADAPTER
# ==============================================================================
class DnsxAdapter(BaseToolAdapter):
    def __init__(self):
        super().__init__(
            ToolMetadata(
                id="dnsx",
                name="dnsx",
                category="dns",
                description="Fast multi-purpose DNS toolkit by ProjectDiscovery",
                binary="dnsx",
                install_command="go install -v github.com/projectdiscovery/dnsx/cmd/dnsx@latest",
                documentation_url="https://github.com/projectdiscovery/dnsx",
                risk_level="safe",
                default_timeout=120,
            )
        )

    def build_command(self, target: str, options: dict[str, Any] | None = None) -> list[str]:
        clean_target = _clean_host(target)
        return ["dnsx", "-d", clean_target, "-a", "-cname", "-resp", "-silent"]

    async def run(
        self,
        target: str,
        options: dict[str, Any] | None = None,
        timeout: float | None = None,
        on_stdout: Callable[[str], Any] | None = None,
        on_stderr: Callable[[str], Any] | None = None,
    ) -> ProcessResult:
        res = await super().run(target, options, timeout, on_stdout, on_stderr)
        if res.exit_code != 0 or res.timed_out:
            return await self.fallback_execution(target, options or {}, timeout or 30.0, on_stdout, on_stderr)
        return res

    async def fallback_execution(
        self,
        target: str,
        options: dict[str, Any],
        timeout: float,
        on_stdout: Callable[[str], None] | None = None,
        on_stderr: Callable[[str], None] | None = None,
    ) -> ProcessResult:
        """Native Python dnspython resolution when dnsx is missing."""
        start_time = time.monotonic()
        clean_target = _clean_host(target)
        await _emit_stream(on_stdout, f"[*] Resolving DNS for {clean_target} using dnspython...\n")

        lines: list[str] = []
        loop = asyncio.get_running_loop()

        def _query_dns():
            res_lines = []
            for qtype in ["A", "AAAA", "CNAME", "MX", "NS", "TXT"]:
                try:
                    answers = dns.resolver.resolve(clean_target, qtype)
                    for rdata in answers:
                        entry = f"{clean_target} [{qtype}] {rdata.to_text()}"
                        res_lines.append(entry)
                except Exception as exc:
                    logger.debug("DNS query error for %s (%s): %s", clean_target, qtype, exc)
            return res_lines

        resolved = await loop.run_in_executor(None, _query_dns)
        for r in resolved:
            lines.append(r)
            await _emit_stream(on_stdout, f"{r}\n")

        duration = max(0.01, round(time.monotonic() - start_time, 3))
        return ProcessResult(
            command=["python-dns-resolver", clean_target],
            exit_code=0,
            stdout="\n".join(lines) + "\n",
            stderr="",
            duration_seconds=duration,
            execution_mode="fallback",
            capability_level="reduced",
            fallback_reason="dnsx binary missing; executed dnspython resolution fallback",
        )

    def normalize_assets(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        assets = []
        ip_pattern = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
        for line in raw_output.splitlines():
            ips = ip_pattern.findall(line)
            for ip in ips:
                assets.append(
                    {
                        "value": ip,
                        "asset_type": "ip",
                        "source": "dnsx",
                    }
                )
        return assets


# ==============================================================================
# 3. HTTPX ADAPTER
# ==============================================================================
_HTTPX_CHECK_CACHE: dict[tuple[str, float], bool] = {}


class HttpxAdapter(BaseToolAdapter):
    def __init__(self):
        super().__init__(
            ToolMetadata(
                id="httpx",
                name="httpx",
                category="http",
                description="Fast and multi-purpose HTTP probe by ProjectDiscovery",
                binary="httpx",
                install_command="go install -v github.com/projectdiscovery/httpx/cmd/httpx@latest",
                documentation_url="https://github.com/projectdiscovery/httpx",
                risk_level="safe",
                default_timeout=180,
            )
        )

    def refresh_installation_status(self) -> tuple[bool, str | None, str | None]:
        """Verify binary is ProjectDiscovery httpx and not Python httpx CLI."""
        installed, path, version = super().refresh_installation_status()
        if not installed or not path:
            return False, None, None
        try:
            mtime = os.path.getmtime(path)
            cache_key = (path, mtime)
            if cache_key in _HTTPX_CHECK_CACHE:
                if _HTTPX_CHECK_CACHE[cache_key]:
                    return True, path, version or "detected"
                else:
                    self.metadata.installed = False
                    self.metadata.executable_path = None
                    self.metadata.version = None
                    return False, None, None

            import subprocess  # nosec B404

            res = subprocess.run([path, "-version"], capture_output=True, text=True, timeout=2)  # nosec B603
            comb = (res.stdout + res.stderr).lower()
            is_pd = "projectdiscovery" in comb or "httpx v" in comb
            _HTTPX_CHECK_CACHE[cache_key] = is_pd
            if is_pd:
                return True, path, version or "detected"
            else:
                self.metadata.installed = False
                self.metadata.executable_path = None
                self.metadata.version = None
                return False, None, None
        except Exception:
            self.metadata.installed = False
            self.metadata.executable_path = None
            self.metadata.version = None
            return False, None, None

    def build_command(self, target: str, options: dict[str, Any] | None = None) -> list[str]:
        target = _validate_target(target)
        return [
            "httpx",
            "-u",
            target,
            "-status-code",
            "-title",
            "-tech-detect",
            "-web-server",
            "-json",
            "-silent",
            "-follow-redirects",
        ]

    async def fallback_execution(
        self,
        target: str,
        options: dict[str, Any],
        timeout: float,
        on_stdout: Callable[[str], None] | None = None,
        on_stderr: Callable[[str], None] | None = None,
    ) -> ProcessResult:
        """Native Python HTTP probe fallback using Python httpx library."""
        import httpx as py_httpx

        from reconx.core.utils.http_client import resolve_and_check_ssrf

        start_time = time.monotonic()
        url = target if target.startswith("http") else f"https://{target}"
        try:
            resolve_and_check_ssrf(url)
        except Exception as ssrf_err:
            err = f"SSRF blocked: {ssrf_err}"
            await _emit_stream(on_stderr, f"{err}\n")
            return ProcessResult(
                command=["python-httpx-probe", target],
                exit_code=1,
                stdout="",
                stderr=err,
                duration_seconds=max(0.01, round(time.monotonic() - start_time, 3)),
                execution_mode="unavailable",
                capability_level="none",
                fallback_reason=err,
            )

        await _emit_stream(on_stdout, f"[*] Probing HTTP service via Python httpx: {url}\n")

        async def _check_redirect_ssrf(response: py_httpx.Response) -> None:
            if response.is_redirect and "location" in response.headers:
                loc = response.headers["location"]
                redirect_url = str(response.url.join(loc))
                resolve_and_check_ssrf(redirect_url)

        lines: list[str] = []
        try:
            async with py_httpx.AsyncClient(
                verify=True,
                follow_redirects=True,
                event_hooks={"response": [_check_redirect_ssrf]},
                timeout=10.0,
            ) as client:
                try:
                    resp = await client.get(url)
                except Exception:
                    # Try http if https failed
                    if url.startswith("https://"):
                        url = url.replace("https://", "http://")
                        resolve_and_check_ssrf(url)
                        resp = await client.get(url)
                    else:
                        raise

                title_match = re.search(r"<title>(.*?)</title>", resp.text, re.IGNORECASE)
                title = title_match.group(1).strip() if title_match else ""
                server = resp.headers.get("server", "unknown")

                record = {
                    "url": str(resp.url),
                    "status_code": resp.status_code,
                    "title": title,
                    "webserver": server,
                    "content_length": len(resp.content),
                    "tech": [server] if server != "unknown" else [],
                }
                out_line = json.dumps(record)
                lines.append(out_line)
                await _emit_stream(
                    on_stdout, f"{resp.status_code} [{title}] ({server}) -> {resp.url}\n"
                )

        except Exception as e:
            err = f"Failed to probe {url}: {e}"
            await _emit_stream(on_stderr, f"{err}\n")
            return ProcessResult(
                command=["python-httpx-probe", target],
                exit_code=1,
                stdout="",
                stderr=err,
                duration_seconds=max(0.01, round(time.monotonic() - start_time, 3)),
                execution_mode="fallback",
                capability_level="reduced",
                fallback_reason=f"httpx probe error: {err}",
            )

        return ProcessResult(
            command=["python-httpx-probe", target],
            exit_code=0,
            stdout="\n".join(lines) + "\n",
            stderr="",
            duration_seconds=max(0.01, round(time.monotonic() - start_time, 3)),
            execution_mode="fallback",
            capability_level="reduced",
            fallback_reason="httpx binary missing; executed Python HTTP probe fallback",
        )

    def normalize_assets(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        assets = []
        for line in raw_output.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                url = data.get("url")
                if url:
                    assets.append(
                        {
                            "value": url,
                            "asset_type": "url",
                            "source": "httpx",
                        }
                    )
                # Technologies
                for tech in data.get("tech", []):
                    assets.append(
                        {
                            "value": f"{tech} on {data.get('url', target)}",
                            "asset_type": "technology",
                            "source": "httpx",
                        }
                    )
            except json.JSONDecodeError:
                if line.startswith("http"):
                    assets.append(
                        {
                            "value": line.split()[0],
                            "asset_type": "url",
                            "source": "httpx",
                        }
                    )
        return assets


# ==============================================================================
# 4. NMAP ADAPTER
# ==============================================================================
class NmapAdapter(BaseToolAdapter):
    def __init__(self):
        super().__init__(
            ToolMetadata(
                id="nmap",
                name="Nmap",
                category="portscan",
                description="Network exploration tool and security / port scanner",
                binary="nmap",
                install_command="sudo apt-get install nmap",
                documentation_url="https://nmap.org",
                risk_level="medium",
                default_timeout=300,
            )
        )

    def build_command(self, target: str, options: dict[str, Any] | None = None) -> list[str]:
        options = options or {}
        clean_target = _clean_host(target)
        top_ports = str(options.get("top_ports", 100))
        return [
            "nmap",
            "-sV",
            "-Pn",
            "-T4",
            "--top-ports",
            top_ports,
            clean_target,
        ]

    def normalize_assets(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        assets = []
        clean_target = _clean_host(target)
        # Match lines like "80/tcp  open  http    Apache httpd 2.4.41"
        port_pattern = re.compile(r"^(\d+)/(tcp|udp)\s+open\s+(\S+)\s*(.*)$", re.MULTILINE)
        for match in port_pattern.finditer(raw_output):
            port, proto, service, version = match.groups()
            assets.append(
                {
                    "value": f"{clean_target}:{port}/{proto}",
                    "asset_type": "port",
                    "source": "nmap",
                }
            )
            if service:
                assets.append(
                    {
                        "value": f"{service} {version}".strip(),
                        "asset_type": "service",
                        "source": "nmap",
                    }
                )
        return assets

    def normalize_findings(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        findings = []
        clean_target = _clean_host(target)
        port_pattern = re.compile(r"^(\d+)/(tcp|udp)\s+open\s+(\S+)\s*(.*)$", re.MULTILINE)
        for match in port_pattern.finditer(raw_output):
            port, proto, service, version = match.groups()
            findings.append(
                {
                    "title": f"Open Port {port}/{proto} ({service})",
                    "description": (
                        f"Port {port}/{proto} is open running {service} "
                        f"({version.strip()}) on {clean_target}."
                    ),
                    "severity": "info",
                    "evidence": match.group(0),
                }
            )
        return findings


DEFAULT_COMMON_WORDLIST = (
    "admin\napi\nlogin\nauth\ndashboard\nrobots.txt\n.env\n.git\nconfig\n"
    "docs\nswagger\nmetrics\nhealth\ntest\ndev\nstatic\nassets\nbackup\n"
    "uploads\nportal\nv1\nv2\ngraphql\nconsole\nphpmyadmin\nindex.html\n"
)


def _resolve_gobuster_wordlist(configured: str | None) -> str:
    path, _meta = wordlist_manager.resolve_wordlist(configured)
    return path


# ==============================================================================
# 5. GOBUSTER ADAPTER
# ==============================================================================
class GobusterAdapter(BaseToolAdapter):
    def __init__(self):
        super().__init__(
            ToolMetadata(
                id="gobuster",
                name="Gobuster",
                category="content_discovery",
                description="Fast directory/file/DNS brute-forcing tool in Go",
                binary="gobuster",
                install_command="sudo apt-get install gobuster",
                documentation_url="https://github.com/OJ/gobuster",
                risk_level="medium",
                default_timeout=240,
            )
        )

    def build_command(self, target: str, options: dict[str, Any] | None = None) -> list[str]:
        options = options or {}
        target = _validate_target(target)
        url = target if target.startswith("http") else f"https://{target}"
        wordlist, _meta = wordlist_manager.resolve_wordlist(options.get("wordlist"))
        return [
            "gobuster",
            "dir",
            "-u",
            url,
            "-w",
            wordlist,
            "-q",
            "--no-error",
        ]

    async def run(
        self,
        target: str,
        options: dict[str, Any] | None = None,
        timeout: float | None = None,
        on_stdout: Callable[[str], Any] | None = None,
        on_stderr: Callable[[str], Any] | None = None,
    ) -> ProcessResult:
        res = await super().run(target, options, timeout, on_stdout, on_stderr)
        if res.exit_code != 0 or res.timed_out:
            return await self.fallback_execution(
                target, options or {}, timeout or 60.0, on_stdout, on_stderr
            )
        return res

    async def fallback_execution(
        self,
        target: str,
        options: dict[str, Any],
        timeout: float,
        on_stdout: Callable[[str], None] | None = None,
        on_stderr: Callable[[str], None] | None = None,
    ) -> ProcessResult:
        """Native Python streaming directory discovery using wordlist_manager.stream_wordlist generator."""
        await _emit_stream(
            on_stdout,
            f"[*] Note: Executing native streaming wordlist directory discovery on {target}...\n",
        )
        start_time = time.monotonic()
        wordlist_path, _ = wordlist_manager.resolve_wordlist(options.get("wordlist"))
        max_words = options.get("max_words", 50)

        base_url = target if target.startswith("http") else f"http://{target}"
        found_lines: list[str] = []

        from reconx.core.utils.http import HttpClient

        client = HttpClient(timeout=min(int(timeout), 10))

        # Directly consume the streaming generator
        for word in wordlist_manager.stream_wordlist(wordlist_path, max_lines=max_words):
            if time.monotonic() - start_time > timeout:
                break
            probe_url = f"{base_url.rstrip('/')}/{word.lstrip('/')}"
            try:
                resp = await client.get(probe_url)
                status_code = resp.get("status", 0)
                if status_code in (200, 204, 301, 302, 307, 308, 401, 403):
                    body_len = len(resp.get("text", "") or "")
                    line = f"/{word.lstrip('/')} (Status: {status_code}) [Size: {body_len}]"
                    found_lines.append(line)
                    await _emit_stream(on_stdout, f"{line}\n")
            except Exception as e:
                logger.debug(f"Fallback probe error for {probe_url}: {e}")

        output_str = "\n".join(found_lines) + ("\n" if found_lines else "")
        duration = max(0.01, round(time.monotonic() - start_time, 3))
        return ProcessResult(
            command=["python-gobuster-streaming-fallback", target],
            exit_code=0,
            stdout=output_str,
            stderr="",
            duration_seconds=duration,
            execution_mode="fallback",
            capability_level="reduced",
            fallback_reason="gobuster binary unavailable or returned error; executed native streaming wordlist discovery",
        )

    def normalize_assets(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        assets = []
        base_url = target if target.startswith("http") else f"https://{target}"
        for line in raw_output.splitlines():
            # Strip ANSI escape codes (e.g. \x1b[2K)
            clean_line = re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", line).strip()
            # Lines look like: "/admin (Status: 301) [Size: 178] [--> /admin/]"
            match = re.match(r"^(\S+)\s+\(Status:\s*(\d+)\)", clean_line)
            if match:
                path, _status = match.groups()
                clean_path = re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", path).strip()
                if not clean_path.startswith("/"):
                    clean_path = "/" + clean_path
                full_url = f"{base_url.rstrip('/')}{clean_path}"
                assets.append(
                    {
                        "value": full_url,
                        "asset_type": "url",
                        "source": "gobuster",
                    }
                )
        return assets


# ==============================================================================
# 6. NUCLEI ADAPTER
# ==============================================================================
PROHIBITED_VULN_TERMS = {
    "cve", "rce", "sqli", "lfi", "xss", "ssrf", "misconfig",
    "vuln", "exploit", "fuzz", "payload"
}
ALLOWED_RECON_TAGS = {"tech", "technology", "exposure", "ssl", "dns", "favicon", "version"}


class NucleiAdapter(BaseToolAdapter):
    """Retired tool adapter.

    Nuclei has been retired from active execution in ReconX v3.0 to enforce a strictly
    reconnaissance-, asset discovery-, and enumeration-only architecture, eliminating all
    association with vulnerability scanning, CVE matching, or exploit payloads.
    """

    def __init__(self):
        meta = ToolMetadata(
            id="nuclei",
            name="Nuclei (Retired)",
            category="retired",
            description="Retired: Vulnerability scanners are prohibited in ReconX pure reconnaissance architecture.",
            binary="nuclei",
            install_command="",
            documentation_url="https://github.com/projectdiscovery/nuclei",
            risk_level="retired",
            default_timeout=0,
        )
        meta.installed = False
        super().__init__(meta)
        self.is_retired = True

    def build_command(self, target: str, options: dict[str, Any] | None = None) -> list[str]:
        raise ValueError(
            "Nuclei is retired: vulnerability scanners and exploit tools are prohibited in ReconX v3.0 pure reconnaissance architecture."
        )

    def normalize_findings(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        return []

    def normalize_assets(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        return []


# ==============================================================================
# 7. KATANA ADAPTER
# ==============================================================================
class KatanaAdapter(BaseToolAdapter):
    def __init__(self):
        super().__init__(
            ToolMetadata(
                id="katana",
                name="Katana",
                category="crawling",
                description="Next-generation web crawler by ProjectDiscovery",
                binary="katana",
                install_command="go install github.com/projectdiscovery/katana/cmd/katana@latest",
                documentation_url="https://github.com/projectdiscovery/katana",
                risk_level="safe",
                default_timeout=180,
            )
        )

    def build_command(self, target: str, options: dict[str, Any] | None = None) -> list[str]:
        options = options or {}
        target = _validate_target(target)
        url = target if target.startswith("http") else f"https://{target}"
        depth = str(options.get("depth", 2))
        cmd = ["katana", "-u", url, "-silent", "-depth", depth, "-field-scope", "fqdn"]
        return cmd

    def normalize_assets(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        assets = []
        seen = set()
        for line in raw_output.splitlines():
            line = line.strip()
            if not line:
                continue
            url = None
            if line.startswith("{"):
                try:
                    data = json.loads(line)
                    request = data.get("request", {})
                    url = request.get("endpoint") or data.get("url")
                except Exception:
                    pass
            elif line.startswith("http"):
                url = line

            if url and url not in seen:
                seen.add(url)
                assets.append(
                    {
                        "value": url,
                        "asset_type": "url",
                        "source": "katana",
                    }
                )
        return assets
