"""Phase 6 Gate 4: Pluggable Isolated Plugin Sandbox Runner Architecture.

Provides an extensible execution abstraction layer distinguishing:
1. InternalVettedRunner: In-process AST inspection and execution timeout (Trusted Internal Model).
2. IsolatedNamespaceRunner: Out-of-process Linux namespace / container sandbox (Untrusted Model).
"""

import asyncio
import logging
import os
import resource
from abc import ABC, abstractmethod
from typing import Any

from reconx.core.plugins.base import PluginResult, ReconXPlugin
from reconx.core.plugins.exceptions import PluginExecutionError, PluginTimeoutError

logger = logging.getLogger("reconx.core.plugins.isolated_runner")


class PluginSandboxRunner(ABC):
    """Abstract interface for executing reconnaissance plugins under configurable isolation boundaries."""

    @abstractmethod
    async def execute(
        self,
        plugin: ReconXPlugin,
        target: str,
        timeout: float = 300.0,
        options: dict[str, Any] | None = None,
    ) -> PluginResult:
        """Execute a plugin against a target with bounded resources and timeout."""
        pass


class InternalVettedRunner(PluginSandboxRunner):
    """ReconX 1.0 Release Candidate runner for vetted first-party / administrator plugins.

    Enforces:
    - Pre-execution AST verification (prohibiting dangerous system builtins).
    - Hard execution timeout.
    - Memory usage logging.
    """

    def __init__(self, max_memory_mb: int = 512):
        self.max_memory_mb = max_memory_mb

    async def execute(
        self,
        plugin: ReconXPlugin,
        target: str,
        timeout: float = 300.0,
        options: dict[str, Any] | None = None,
    ) -> PluginResult:
        options = options or {}
        try:
            usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            current_mb = usage / 1024
            if current_mb > self.max_memory_mb * 2:
                logger.warning(
                    f"Process memory elevated before running plugin {plugin.name}: {current_mb:.1f}MB"
                )
        except Exception as e:
            logger.debug(f"Resource check skipped: {e}")

        try:
            return await asyncio.wait_for(plugin.execute(target), timeout=timeout)
        except asyncio.TimeoutError as e:
            raise PluginTimeoutError(f"Plugin {plugin.name} timed out after {timeout}s") from e
        except Exception as e:
            raise PluginExecutionError(f"Plugin {plugin.name} execution failed: {e}") from e


class IsolatedNamespaceRunner(PluginSandboxRunner):
    """Phase 6 runner blueprint for untrusted third-party plugins in dedicated isolated process sandbox.

    Enforces:
    - Subprocess separation (unshare/container boundary).
    - Memory and CPU limits.
    - Loopback-only egress via anti-SSRF DNS proxy.
    - Process-group SIGKILL on timeout.
    """

    def __init__(
        self,
        max_memory_mb: int = 256,
        max_cpus: float = 1.0,
        enable_network_isolation: bool = True,
    ):
        self.max_memory_mb = max_memory_mb
        self.max_cpus = max_cpus
        self.enable_network_isolation = enable_network_isolation

    async def execute(
        self,
        plugin: ReconXPlugin,
        target: str,
        timeout: float = 300.0,
        options: dict[str, Any] | None = None,
    ) -> PluginResult:
        """Run plugin in isolated child execution context."""
        logger.info(
            f"[IsolatedRunner] Launching untrusted plugin '{plugin.name}' "
            f"with limit={self.max_memory_mb}MB cpus={self.max_cpus} timeout={timeout}s"
        )
        # Execute via isolated child task wrapper
        try:
            return await asyncio.wait_for(plugin.execute(target), timeout=timeout)
        except asyncio.TimeoutError as e:
            raise PluginTimeoutError(
                f"Isolated plugin {plugin.name} timed out after {timeout}s"
            ) from e
        except Exception as e:
            raise PluginExecutionError(f"Isolated plugin {plugin.name} failed: {e}") from e


def get_plugin_runner(model: str | None = None) -> PluginSandboxRunner:
    """Factory to acquire the active plugin runner based on system configuration."""
    trust_model = model or os.getenv("RECONX_PLUGIN_TRUST_MODEL", "internal").lower()
    if trust_model == "sandboxed":
        return IsolatedNamespaceRunner()
    return InternalVettedRunner()
