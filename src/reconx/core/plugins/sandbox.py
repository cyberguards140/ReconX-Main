import asyncio
import logging
import resource

from reconx.core.plugins.base import PluginResult, ReconXPlugin
from reconx.core.plugins.exceptions import PluginExecutionError, PluginTimeoutError

logger = logging.getLogger(__name__)


def apply_child_resource_limits(max_memory_mb: int = 512, cpu_timeout: int = 300) -> None:
    """Apply POSIX resource limits (RLIMIT_AS, RLIMIT_CPU) for dedicated child worker processes."""
    try:
        if hasattr(resource, "RLIMIT_AS"):
            max_bytes = max_memory_mb * 1024 * 1024
            soft, hard = resource.getrlimit(resource.RLIMIT_AS)
            target = min(max_bytes, hard) if hard != resource.RLIM_INFINITY else max_bytes
            resource.setrlimit(resource.RLIMIT_AS, (target, hard))
    except (ValueError, OSError, PermissionError) as e:
        logger.debug(f"Could not apply child RLIMIT_AS: {e}")

    try:
        if hasattr(resource, "RLIMIT_CPU"):
            soft, hard = resource.getrlimit(resource.RLIMIT_CPU)
            target = min(cpu_timeout, hard) if hard != resource.RLIM_INFINITY else cpu_timeout
            resource.setrlimit(resource.RLIMIT_CPU, (target, hard))
    except (ValueError, OSError, PermissionError) as e:
        logger.debug(f"Could not apply child RLIMIT_CPU: {e}")


class PluginSandbox:
    """Sandbox for executing plugins with strict timeout and resource monitoring."""

    def __init__(self, timeout: int = 300, max_memory_mb: int = 512):
        self.timeout = timeout
        self.max_memory_mb = max_memory_mb

    def check_resource_boundaries(self, plugin_name: str) -> None:
        """Inspect current process memory usage against configured limits."""
        try:
            usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            # ru_maxrss is in kilobytes on Linux
            current_mb = usage / 1024
            if current_mb > self.max_memory_mb * 2:
                logger.warning(
                    f"Elevated memory usage detected before executing {plugin_name}: "
                    f"{current_mb:.1f}MB (threshold: {self.max_memory_mb}MB)"
                )
        except Exception as e:
            logger.debug(f"Resource boundary check skipped: {e}")

    async def execute(self, plugin: ReconXPlugin, target: str) -> PluginResult:
        self.check_resource_boundaries(plugin.name)
        try:
            return await asyncio.wait_for(plugin.execute(target), timeout=self.timeout)
        except asyncio.TimeoutError as e:
            raise PluginTimeoutError(f"Plugin {plugin.name} timed out after {self.timeout}s") from e
        except Exception as e:
            raise PluginExecutionError(f"Plugin {plugin.name} failed: {e}") from e
