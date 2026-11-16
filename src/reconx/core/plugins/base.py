from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel

from reconx.core.plugins.permissions import PluginPermission


class PluginResult(BaseModel):
    status: str
    findings: list[dict[str, Any]] = []
    assets: list[dict[str, Any]] = []
    logs: list[str] = []
    errors: list[str] = []


class ReconXPlugin(ABC):
    name: str = ""
    version: str = ""
    author: str = ""
    description: str = ""
    category: str = ""
    requires: list[str] = []
    permissions: list[PluginPermission] = []

    async def validate(self) -> bool:
        """Validate if the plugin can run."""
        return True

    @abstractmethod
    async def execute(self, target: str) -> PluginResult:
        """Execute the plugin on the given target."""

    async def cleanup(self) -> None:
        """Cleanup resources after execution (optional override)."""
        return None
