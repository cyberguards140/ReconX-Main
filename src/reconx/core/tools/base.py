import logging
import os
import re
import shutil
import subprocess  # nosec B404
from abc import abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from reconx.core.jobs.process_manager import ProcessManager, ProcessResult
from reconx.core.plugin_interface import PluginInterface

logger = logging.getLogger("reconx.core.tools.base")


@dataclass
class ToolMetadata:
    id: str
    name: str
    category: str
    description: str
    binary: str
    version_command: list[str] = field(default_factory=lambda: ["--version"])
    install_command: str = ""
    documentation_url: str = ""
    risk_level: str = "low"  # safe, low, medium, high
    default_timeout: int = 300
    supports_streaming: bool = True
    installed: bool = False
    version: str | None = None
    executable_path: str | None = None


_VERSION_CACHE: dict[tuple[str, float], str] = {}


class BaseToolAdapter(PluginInterface):
    """Abstract base class for all ReconX tool adapters."""

    def __init__(self, metadata: ToolMetadata):
        self.metadata = metadata
        self.process_manager = ProcessManager()
        self.refresh_installation_status()

    @property
    def id(self) -> str:
        return self.metadata.id

    @property
    def name(self) -> str:
        return self.metadata.name

    @property
    def category(self) -> str:
        return self.metadata.category

    @property
    def is_installed(self) -> bool:
        return self.metadata.installed

    @property
    def default_timeout(self) -> int:
        return self.metadata.default_timeout

    def _detect_version(self, executable_path: str) -> str:
        """Attempt to extract exact SemVer string from binary."""
        try:
            mtime = os.path.getmtime(executable_path)
            cache_key = (executable_path, mtime)
            if cache_key in _VERSION_CACHE:
                return _VERSION_CACHE[cache_key]
        except OSError:
            cache_key = None

        for flag in ["--version", "-version", "version", "-v"]:
            try:
                res = subprocess.run(  # nosec B603
                    [executable_path, flag],
                    capture_output=True,
                    text=True,
                    timeout=1.5,
                )
                output = (res.stdout or "") + (res.stderr or "")
                m = re.search(r"(\d+\.\d+(?:\.\d+)?)", output)
                if m:
                    ver = m.group(1)
                    if cache_key:
                        _VERSION_CACHE[cache_key] = ver
                    return ver
            except Exception as v_err:
                logger.debug(f"Version detection with {flag} failed: {v_err}")
                continue
        if cache_key:
            _VERSION_CACHE[cache_key] = "detected"
        return "detected"

    def refresh_installation_status(self) -> tuple[bool, str | None, str | None]:
        """Check if binary exists in PATH and detect version if present."""
        path = shutil.which(self.metadata.binary)
        if path:
            self.metadata.installed = True
            self.metadata.executable_path = path
            if not self.metadata.version or self.metadata.version == "detected":
                self.metadata.version = self._detect_version(path)
            return True, path, self.metadata.version
        else:
            self.metadata.installed = False
            self.metadata.executable_path = None
            self.metadata.version = None
            return False, None, None

    @abstractmethod
    def build_command(self, target: str, options: dict[str, Any] | None = None) -> list[str]:
        """Construct safe command line arguments array."""
        pass

    async def run(
        self,
        target: str,
        options: dict[str, Any] | None = None,
        timeout: float | None = None,
        on_stdout: Callable[[str], Any] | None = None,
        on_stderr: Callable[[str], Any] | None = None,
    ) -> ProcessResult:
        """Execute the tool or run safe native fallback if binary is not installed."""
        options = options or {}
        tout = timeout or self.default_timeout

        self.refresh_installation_status()

        if not self.metadata.installed:
            logger.warning(
                f"Binary '{self.metadata.binary}' for {self.id} is not installed on PATH. "
                "Attempting fallback or reporting missing tool."
            )
            return await self.fallback_execution(target, options, tout, on_stdout, on_stderr)

        cmd = self.build_command(target, options)
        return await ProcessManager.run_command(
            command=cmd,
            timeout=tout,
            on_stdout=on_stdout,
            on_stderr=on_stderr,
        )

    async def fallback_execution(
        self,
        target: str,
        options: dict[str, Any],
        timeout: float,
        on_stdout: Callable[[str], Any] | None = None,
        on_stderr: Callable[[str], Any] | None = None,
    ) -> ProcessResult:
        """Default fallback when external binary is missing."""
        hint = self.metadata.install_command or f"apt install {self.metadata.binary}"
        msg = (
            f"[-] Binary '{self.metadata.binary}' ({self.name}) is missing from system.\n"
            f"[-] Install instructions: {hint}\n"
        )
        if on_stderr:
            try:
                import asyncio as _asyncio
                if _asyncio.iscoroutinefunction(on_stderr):
                    await on_stderr(msg)
                else:
                    on_stderr(msg)
            except Exception as exc:
                logger.debug("Error invoking on_stderr callback: %s", exc)

        return ProcessResult(
            command=[self.metadata.binary, target],
            exit_code=1,
            stdout="",
            stderr=msg,
            duration_seconds=0.1,
            execution_mode="unavailable",
            capability_level="none",
            fallback_reason=f"Binary '{self.metadata.binary}' ({self.name}) is missing from system.",
        )

    def normalize_assets(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        """Normalize raw output into structured assets: [{'value': '...', 'asset_type': '...'}]"""
        return []

    def normalize_findings(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        """Normalize raw output into structured findings: [{'title': '...', 'severity': '...'}]"""
        return []

    async def execute(self, config: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """PluginInterface implementation allowing ToolAdapter to run directly inside plugin system."""
        target = context.get("target", "localhost")
        timeout = float(config.get("timeout", self.default_timeout))
        options = config.get("options", {})
        result = await self.run(target=target, options=options, timeout=timeout)
        assets = self.normalize_assets(result.stdout, target)
        findings = self.normalize_findings(result.stdout, target)
        return {
            "plugin": self.metadata.id,
            "exit_code": result.exit_code,
            "duration_seconds": result.duration_seconds,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "assets": assets,
            "findings": findings,
            "execution_mode": getattr(result, "execution_mode", "native"),
            "capability_level": getattr(result, "capability_level", "full"),
            "fallback_reason": getattr(result, "fallback_reason", None),
        }
